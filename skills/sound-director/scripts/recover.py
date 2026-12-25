#!/usr/bin/env python3
"""Subtract an authorized, time-shifted copy of a known recording from a local mix.

Use the same rate and mono or stereo channels. A mono reference is applied
equally to both stereo channels. Requires one positive gain,
integer delay, and at least 250 ms and half the known length and energy in
the mix. Edits, panning, drift, effects or dynamics may defeat cancellation.
Always audition the estimates. Correlated material can be removed with the copy.
"""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy import fft
import soundfile as sf


def align(mix, known, rate):
    # Regularized phase correlation. Suppress bins near the recording noise floor.
    size = fft.next_fast_len(len(mix) + len(known) - 1, real=True)
    cross = np.zeros(size // 2 + 1, dtype=np.complex64)
    for channel, track in enumerate(mix.T):
        cross += fft.rfft(track, size) * fft.rfft(known[:, channel % known.shape[1]], size).conj()
    scale = np.abs(cross)
    if not np.isfinite(scale).all() or scale.max() == 0:
        raise ValueError('No usable signal.')
    cross /= np.maximum(scale, scale.max() * 1e-6)
    correlation = fft.irfft(cross, size, overwrite_x=True)
    peak = int(correlation.argmax())
    value = float(correlation[peak])
    lag = peak if peak < len(mix) else peak - size
    # Check for a unique best sample as well as competing events outside 1 ms.
    correlation[peak] = 0
    second = float(correlation.max())
    radius = rate // 1000
    correlation[np.arange(peak - radius, peak + radius + 1) % size] = 0
    rival = float(np.abs(correlation).max())
    if value < .015 or second >= value * .9999 or rival >= value * .65:
        raise ValueError('Weak or ambiguous alignment. Check for repeats, processing or a different take.')
    return lag, dict(phase_peak=value, competing_peak=rival, next_sample_peak=second)


def weighted_median(values, weights):
    order = np.argsort(values)
    cumulative = np.cumsum(weights[order], dtype=np.float64)
    return float(values[order[np.searchsorted(cumulative, cumulative[-1] / 2)]])


def estimate(track, reference):
    # In short windows, unrelated layers tend to dominate different frequencies.
    # Give greater weight to bins carrying energy in the known recording.
    width = 2048
    hop = width // 2
    window = np.sqrt(np.hanning(width)).astype('float32')

    def spectrum(samples):
        padded = np.pad(samples, hop)
        blocks = np.lib.stride_tricks.sliding_window_view(padded, width)[::hop]
        return fft.rfft(blocks * window)

    source = spectrum(reference)
    power = np.abs(source)**2
    selected = power > power.max() * 1e-6
    weights = power[selected]
    if len(weights) < 32:
        raise ValueError('Insufficient spectral evidence.')
    ratio = spectrum(track)[selected] / source[selected]
    del source, power, selected
    gain = weighted_median(ratio.real, weights)
    deviation = weighted_median(np.abs(ratio - gain), weights)
    # Reject a coherent second level or missing section even when the median fits.
    inconsistent = np.abs(ratio.real - gain) > .35 * gain
    close_to_real = np.abs(ratio.imag) < .05 * gain
    conflict = float(weights[inconsistent & close_to_real].sum() / weights.sum())
    if not (gain > 0 and deviation < .45 * gain and conflict <= .1):
        raise ValueError('Weak evidence for one positive fixed gain.')
    return dict(gain=gain, median_complex_deviation=deviation, conflicting_fraction=conflict)


def energy(samples):
    return float(np.sum(samples * samples, dtype=np.float64))


def recover(mix, known, out, *, memory_mib=1024):
    """Write full-length float WAVs and return the report. Positive lag delays known."""
    out = Path(out)
    if out.exists() or out.is_symlink():
        raise FileExistsError('Choose a new output directory.')
    with sf.SoundFile(mix) as a, sf.SoundFile(known) as b:
        rate = a.samplerate
        if rate != b.samplerate or not 8000 <= rate <= 192000:
            raise ValueError('Supply the same sample rate (8–192 kHz).')
        if not 1 <= b.channels <= a.channels <= 2:
            raise ValueError('Use matching mono/stereo channels or a mono reference for stereo.')
        if min(len(a), len(b)) < rate / 4:
            raise ValueError('Use clips of at least 250 ms.')
        # Float32 samples, complex64 spectra, FFT scratch and weighted order statistics.
        required = (48 * (len(a) + len(b)) + 2**20 - 1) // 2**20
        if required > memory_mib:
            raise ValueError(f'Estimated working arrays need {required} MiB. Shorten the files or '
                             'increase --memory-mib if enough RAM is available.')
        x, y = [f.read(dtype='float32', always_2d=True) for f in (a, b)]
        if len(x) != len(a) or len(y) != len(b):
            raise ValueError('Incomplete audio read.')
    if not all(np.isfinite(z).all() for z in (x, y)):
        raise ValueError('Non-finite audio.')
    lag, evidence = align(x, y, rate)
    start, offset = max(0, lag), max(0, -lag)
    count = min(len(x) - start, len(y) - offset)
    ref = y[offset:offset + count]
    if count < max(rate / 4, len(y) / 2) or energy(ref) < energy(y) / 2:
        raise ValueError('Insufficient overlap with known recording.')
    part = x[start:start + count]
    estimates = [estimate(channel, ref[:, i % ref.shape[1]]) for i, channel in enumerate(part.T)]
    gains = [item['gain'] for item in estimates]
    gain = sum(gains) / len(gains)
    if max(gains) - min(gains) > .1 * gain:
        raise ValueError('Inconsistent channel gains.')
    removed = np.zeros_like(x)
    removed[start:start + count] = gain * ref
    residual = x - removed
    if not np.isfinite(residual).all() or energy(residual[start:start + count]) >= energy(part):
        raise ValueError('Subtraction does not reliably reduce energy.')
    report = dict(rate=rate, estimated_working_mib=required, frames=len(x),
                  lag_samples=lag, lag_seconds=lag / rate, lag_convention='Positive delays known',
                  gain=gain, overlap_frames=count, known_energy_fraction=energy(ref) / energy(y),
                  channels=estimates, **evidence,
                  uncertainty='Median complex deviation measures weighted spectral gain scatter, '
                              'not a confidence interval. Check for bleed and correlated material.')
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as folder:
        temp = Path(folder) / 'result'
        temp.mkdir()
        for name, samples in [('removed', removed), ('residual', residual)]:
            container = 'RF64' if samples.nbytes + 4096 >= 2**32 else 'WAV'
            sf.write(temp / (name + '.wav'), samples, rate, subtype='FLOAT', format=container)
        (temp / 'report.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
        if out.exists() or out.is_symlink():
            raise FileExistsError('Output appeared during export.')
        temp.rename(out)
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('mix', 'known', 'out'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--memory-mib', type=int, default=1024,
                        help='Budget for estimated working arrays (48 bytes per combined frame, default 1024 MiB).')
    args = parser.parse_args()
    try:
        print(json.dumps(recover(**vars(args)), indent=2))
    except (ValueError, OSError, RuntimeError) as exc:
        parser.error(str(exc))

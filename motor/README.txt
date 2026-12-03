C360 Smart Sampling v0.4 (experimental, GPL-3.0; mapper/NCW LGPL-3.0, see source notices).
Python + numpy + scipy. Extract RAR with extract.py (Linux libarchive), or unpack manually.
python bridge.py "TROMPETA 2.nki" samples decoded --group 6 --velocity 100
python smart.py decoded output --count 6
python validate.py output/TROMPETA.hdr
The optimizer expects single-group 16-bit PCM WAV and unique roots. It uses spectral-band distance and pitch distance, then waveform matching and crossfade. It extends outer zones to MIDI 0/127; extreme pitches may sound unnatural. Kontakt fine tuning, gain, original loops, scripts and group conditions are not reproduced. Output is experimental; no hardware or listening validation. Firmware unchanged. Keep source sample licenses in mind. Do not distribute converted instruments without permission.

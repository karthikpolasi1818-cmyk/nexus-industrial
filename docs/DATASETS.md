# Dataset provenance

## NASA C-MAPSS FD001 (simulated turbofan degradation)
Official catalog: https://data.nasa.gov/dataset/cmapss-jet-engine-simulated-data
Official archive URL linked in the catalog: https://data.nasa.gov/docs/legacy/CMAPSSData.zip
Download: `python -m nexus.data cmapss`
Downloaded successfully in the development environment on Dec 17, 2026.
Observed archive SHA-256: 74bef434a34db25c7bf72e668ea4cd52afe5f2cf8e44367c55a82bfd91a5a34f
The catalog labels the license unspecified. Do not redistribute the archive without verifying applicable rights; use the official download and cite A. Saxena, K. Goebel, D. Simon and N. Eklund (2008), *Damage Propagation Modeling for Aircraft Engine Run-to-Failure Simulation*, PHM08.

FD001 is single operating-condition/single-fault-mode, high-pressure compressor degradation. Data are simulated, not real-world measurements. 26 actual columns: unit ID, operational cycle, three operational settings, 21 sensor measurements. The project preserves native anonymous sensor numbers and units; no sensor alias is invented. Frequency-domain analysis is not applicable to arbitrary cycle snapshots. Training RUL = final observed cycle - current cycle. Target for horizon classifier = RUL <= 30 cycles. Official test files terminate before failure; evaluate each engine using the provided final RUL vector. Do not compute official-test RUL by subtracting from its truncated trajectory endpoint.

Files:
- data/cmapss/train_FD001.txt
- data/cmapss/test_FD001.txt
- data/cmapss/RUL_FD001.txt

## UCI AI4I 2020
Official catalog: https://archive.ics.uci.edu/dataset/601/ai4i
Official download URL: https://archive.ics.uci.edu/static/public/601/ai4i%2B2020%2Bpredictive%2Bmaintenance%2Bdataset.zip
Download: `python -m nexus.data ai4i`
Downloaded successfully during development. SHA-256: f601f14294bcf190f9d720676b7f0aea46a26cde9ab8ebc7b4f8174d9d26b252
License: CC BY 4.0. Cite *AI4I 2020 Predictive Maintenance Dataset* (2020), UCI Machine Learning Repository, https://doi.org/10.24432/C5HS5C.
Synthetic manufacturing process samples. Separate experiment only: input Type, air/process temperature (K), speed (rpm), torque (Nm), tool wear (min); binary targets Machine failure, TWF, HDF, PWF, OSF, RNF. UDI, Product ID and failure-mode labels are excluded from predictors. Contemporaneous labels do not support claims of future-horizon prediction. A stratified holdout follows the binary machine failure label; rare fault classes may lack enough positive examples. No merger with NASA data.

## Original demo
`python -m nexus.data demo` generates a seeded C-MAPSS-shaped training dataset. Signal levels and wear processes are original artificial values, not NASA or real measurements. Separate synthetic live runs use another seed and independent equipment identity. Model domain mismatch is rejected.

## Other datasets
NASA IMS, Paderborn and PHM challenge datasets are not integrated. Their data licenses, sampling rates and targets must be evaluated before creating separate adapters. Do not imply validated support for other machines.

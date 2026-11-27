# Bounded replay custody (2026-11-27)

The unchanged 66-case independent oracle is being staged under the amended T-1410
contract. This is synthetic diagnostic work; final integrated acceptance remains
unverified. Original observations and expectations are preserved.

Recovered clean branch: `54a4877cb44ba497959d20410d0739a5fdc3fb77`.
Actual host: `nagimov-timur-x` (R1001); existing Python 3.15.0 and uv 0.13.8.
The prior attempt ran on R1002; that hostname is historical evidence only.

Original test SHA-256:
`3049b1aeca802b57d3b3c1c7af728fb8c74d76d8697a501af7fbccfac637662b`.
Original observations SHA-256:
`333c5b255d24f26d1edb49e9a651d79a03d24b0b9e6fe89b7ab774872d3d84bb`.
Original 30 failures / 36 passes at `ab5141a` remain immutable history.

Exact helper and rank objects were absent in both this checkout and its local
origin vault. Lead messages #5291–5302 supplied original gzip/base64 byte relays.
Decoded files reside only in ignored `replay-staging/`, with mode 0444:

| File | Original Git pin | Bytes | Independently verified SHA-256 |
| --- | --- | ---: | --- |
| capacity_evidence.py | `0928b0e7cecbb290f7835edb20d9def7bc9049fd` | 8845 | `335b9e5f0ff200068a9cdb9383d03087bd1807289e8b24edc8a9b36fe9a93495` |
| rank.py | `3fc4288cb1ece3b9054ced51aa8c4d8c5690d8f2` | 32523 | `d9ddac402e4c199b58e57c68185e6d060c25982b45a7d3a3e10c15d6facc5577` |

Source inspection before execution found that this rank imports `is_excluded` and
`positive_query`, absent from the recovered branch's parser. Reported #5303 before
any replay. A parser candidate exists in local Git at
`b48db3049e34558dcd76aeeca7901a9d6ebcee9e:src/search/understand.py`:
60327 bytes, SHA-256
`4acd85be8d5286399a32552757e6650b7dff13250d5f52dc807be5b2f41221a8`.
Its identity against the original rank checkpoint still needs confirmation.

No replay, production/test changes, merges, installs, full check or publication
has occurred at this custody checkpoint. Base API/context remain from recovered
HEAD. No replacement helpers or stubs were created.

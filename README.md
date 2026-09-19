# rpclat-probe

Probe JSON-RPC endpoints for latency and block freshness. Python 3.10+, stdlib only.

## Quick start

    python -m rpclat endpoints.txt --samples 5

`endpoints.txt` holds one endpoint per line. Use a URL alone or a label followed by a URL.

    # local dev chain
    local http://127.0.0.1:8545
    mainnet https://rpc.internal:8545

The probe calls `eth_blockNumber` repeatedly and reports per-endpoint timing.

    endpoint             ok fail     min     med     max      block
    ----------------------------------------------------------------
    local                 5    0     1.1     1.3     2.0   21884421
    mainnet               5    0    84.2   102.7   155.9   21884421

## Flags

| flag | default | meaning |
| --- | --- | --- |
| `endpoints` | required | path to endpoint list |
| `--samples` | `5` | calls per endpoint |
| `--timeout` | `5.0` | seconds per HTTP request |
| `--db` | unset | write raw samples to a SQLite file |

There are no environment variables. Labels are truncated to 20 columns in the table.

## Exit codes

| code | meaning |
| --- | --- |
| `0` | every RPC call returned a block number |
| `1` | at least one call failed |
| `2` | usage, endpoint file, or SQLite error |

## Sample run

    python -m rpclat endpoints.txt --samples 3 --timeout 2 --db samples.db

    endpoint             ok fail     min     med     max      block
    ----------------------------------------------------------------
    local                 3    0     1.0     1.2     1.5   21884421

`samples.db` gets one row per attempt: endpoint, sample index, latency, block, and error.

## Tests

    python -m unittest discover -s tests -v

MIT licensed.

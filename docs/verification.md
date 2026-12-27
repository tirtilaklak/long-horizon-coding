# What a successful check establishes

A pass count of 595 can hide an exchange between two tests. A file checksum alone cannot tell you whether the two rows were consecutive. The release checks both the bytes and the relationships between records.

## Start with a trusted copy

The [version 2 paper](https://doi.org/10.5281/zenodo.25675714) and its [exact manuscript commit](https://github.com/tirtilaklak/long-horizon-coding/tree/9b95381555d1eaf822179a205a5009efcba5f21d) are unchanged. Checker 1.1.0 adds the uncapped totals and logged gaps in a separate file. The [release](https://github.com/tirtilaklak/long-horizon-coding/releases/tag/v1.1.0) lists the archive digest and the verifier digest in SHA256SUMS. Compare them with your local files before running code. If you trust a Git checkout instead, use the exact release commit.

Run these two commands from the checkout or the extracted ZIP using Python 3.11 or later.

```sh
python verify.py
python -O verify.py
```

Both commands run both checks. A failure in either check returns a nonzero exit status. A changed count can produce two independent diagnostics.

| Check | What it measures |
| --- | --- |
| Integrity | The ordered file manifest must match the checkout or ZIP fingerprint in the trusted verifier. The verifier checks every listed digest. Both ledger folders require exact membership. The fingerprint replaces only the verifier’s own digest with zeros to avoid a circular hash. The actual verifier digest is still compared with the manifest. |
| Content | The checker reconstructs the capped totals, score flags and raw trends for each archive and task. It joins each witness to the two observed steps, checks both pass counts and reconciles repeated tests, affected steps, endpoint flags and recovery. It recomputes every summary field and all leave-one-repository-out rows. |
| Source rebuild | Only the original archives establish which rows existed, whether all matching events were included, how the phases ended and whether the node IDs, rosters and test-file bytes matched. The rebuild also confirms the count supplement against iteration logs. |

Regenerating a local manifest cannot authenticate changed data. Anyone who can replace the verifier and the manifest together can change both checks. Obtain the verifier or release identity independently.

The first checker accepted an impossible predecessor, wrong pass counts, an empty summary, a header-only omission table, an extra count and flipped raw growth flags. The [distribution tests](../tests/test_distribution.py) repeat all six changes on temporary copies of the checkout and ZIP, with the original hashes and with refreshed local hashes. They require a specific content diagnostic as well as an integrity failure. Tests also cover duplicate ZIP and manifest entries. Missing, skipped and abnormal stages in a valid pytest report remain unobserved. A damaged report stops the comparison.

## Rebuild a release

From a clean checkout follow the [source instructions](../README.md#rebuild-from-the-original-archives). Use a new output directory. Require identical bytes for all four tables and the count supplement. The workflow’s optional archive run performs this larger check. The routine workflow runs the project tests, the two patches separately and together, and the offline checks on both distributions.

```sh
python package.py dist --unpack dist/mirror
(cd dist && sha256sum --check *.zip.sha256)
(cd dist/mirror && python verify.py)
```

The package builder uses the committed file inventory and deterministic ZIP metadata. It cannot refresh the pins. For a new edition, review the exact staged files, the four original hashes and both manifests before approving new fingerprints. Keep raw reports and logs private.

An external rerun can [report a match or discrepancy](https://github.com/tirtilaklak/long-horizon-coding/issues/new?template=replication.yml). Include release, environment, command, observed totals, missing coverage and the difference from the published result. Remove private logs and credentials.

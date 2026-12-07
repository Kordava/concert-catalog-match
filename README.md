# Concert Catalog Match

A music librarian can reconcile a concert program with a score catalog and
see which entries need manual review. In the synthetic demo, `Moon Blue`,
`Blue Moo`, and `BlueMoon` all find score `score-17` for `Blue Moon`.
`Blue Blue` has no match.

[Run and verify the demo](#run-and-verify-the-demo).

## Run and verify the demo

Use CPython 3.12.x and a POSIX shell with `mktemp` and `diff`. The demo and
tests were verified on Linux with CPython 3.12.3. From the repository root,
install the zipapp and run it from a separate directory.

```sh
project=$(pwd)
demo_dir=$(mktemp -d)
tool="$demo_dir/concert-catalog-match"
python3.12 -B -m zipapp src -p '/usr/bin/env python3.12' -o "$tool"
cd "$demo_dir"
"$tool" "$project/examples/program.json" | diff -u "$project/examples/expected.json" -
cd "$project"
python3.12 -B -m unittest discover -s tests -v
```

The comparison produces no output when all four program results match.
Each row reports `matched`, `unmatched`, or `review`. Review rows list all
best-scoring IDs in sorted order.

## Why matches consume word occurrences

Checking each word independently can let both words in `Blue Blue` match one
instance of `Blue`. The [matcher](src/matching.py) subtracts counts of shared
words and permits one insertion, deletion, or substitution across the title.
For different word counts, it compares joined forms in the original order
to allow missing spaces. It folds case and normalizes Unicode composition and
whitespace. A result that needs zero edits ranks first. The
[CLI tests](tests/test_cli.py) include a catalog with ties, in both row orders.

The input contains a `catalog` list of unique string IDs with titles and a
`program` list of title strings. See the [synthetic input](examples/program.json)
for both fields.

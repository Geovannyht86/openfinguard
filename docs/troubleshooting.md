# Troubleshooting

| What you see | Why | What to do |
|---|---|---|
| `INCOMPLETE`: no rule had data to check | Empty input, a mistyped table name, or `--rules`/`--exclude` left nothing | `openfinguard validate FILE` lists what was loaded and which names nothing reads |
| `INCOMPLETE`: records could not be read | Amounts such as `12,50`, missing ids, binary floats | Run without `--exclude` and look at `DQ001`: it names record, field and problem |
| `INCOMPLETE`: a rule reached its finding limit | More than 1,000 findings in one rule | Usually one cause repeated. Fix it, or raise `--max-findings-per-rule` |
| `INCOMPLETE`: a rule stopped with an error | Nearly always a custom invariant | The error is in the report; test the invariant with that record |
| A rule is *not applicable* | Its collection or table is not in the data | Check the names in [data-format.md](data-format.md) |
| Many `LG004`, `TG003`, `TG006` or `LN003` orphans | Partial data: the referenced records are outside the export or filter | Export related tables for the same period; see [performance.md](performance.md) |
| `DQ001` for every row of a PostgreSQL column | The column is `real` or `double precision` | Money does not fit exactly in those types. Fix the column, or cast it to `numeric` in a view after reviewing the rounding |
| `duplicate key ... in a JSON object` | The same key twice; parsers would keep only the last | Merge the two lists where the file is produced |
| `line N: 7 values for 6 columns` | An unquoted separator inside a CSV value | Quote the values, or export with another separator |
| `cannot connect: the connection string is not valid` | Special characters in the password | Percent-encode them in a URL, or use `PGPASSWORD` or `~/.pgpass`. The text is withheld because it may hold the password |
| A suppression *matches no finding* | The problem was fixed, or its evidence changed | Remove it, or review the new finding |
| Odd characters in a Windows console | The console is not UTF-8 | They are shown as `\uXXXX`; use `-o report.html` |

Still stuck? Open an [issue](https://github.com/Geovannyht86/openfinguard/issues) with the
command, the version and a small synthetic dataset. Never attach real financial data.

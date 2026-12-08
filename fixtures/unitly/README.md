# Unitly

A small command-line unit converter for the workshop floor: lengths, masses and temperatures.

```
unitly 12.5 in mm      # 12.5 in = 317.5 mm
unitly 70 F C          # 70 F = 21.11 C
```

- `src/Unitly/`: the tool. Unit tables in `Units/`, the printed line in `Output/`.
- `tests/Unitly.Checks/`: plain checks, run as a console app.
- `packaging/`: the installer build, with its own solution.

Written to demonstrate the never-say-it-twice plugin. Not real software, and no client code.

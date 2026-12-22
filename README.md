# NuGet Pack Coverage

After `dotnet pack`, check that a clean CI output directory has precisely the intended packages. Read IDs from the root `.nuspec` in each `.nupkg`, not the filename. Report missing IDs, unexpected packages, duplicate archives for one ID, and malformed input.

```sh
python pack_coverage.py artifacts --expect Example.Core --expect Example.GitHub
python -B -m unittest -v
```

Use the same intended ID list on every applicable runner. Keep symbol sidecars and other build outputs separated if you want to validate them as well. Exit 0 is a match, 1 an inventory mismatch, 2 invalid input. Python 3.10+ and its standard library suffice.

The CLI does not extract or edit files, redo a build, validate package contents beyond the ID, verify signatures or versions, or prove that files are fresh. Start with a clean artifact directory. The tests use synthetic NuGet ZIP layouts, not the upstream .NET workflow.

Example case: [si-dotnet-packages #208](https://github.com/sondresjolyst/si-dotnet-packages/issues/208).

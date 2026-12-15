# kestrel-assets

Images that Kestrel, METR's pull request reviewer, shows in its reviews: the severity, type and risk badges and the
Retrigger button in `badges/`. They live in a public repository because GitHub loads a comment's images without the
reader's sign-in.

`make_badges.py` redraws every image but `rerun.svg`, which older reviews still show; its docstring names the fonts it
needs.

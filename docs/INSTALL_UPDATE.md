# Install this update in the preserved working project

Download `asp-warehouse-planner-audit-core-v0.1.zip` to `C:\Users\Phill\Downloads`. The working directory remains `~/MotherLand/knowledge-representation-project`; it does not need to match the eventual repository name.

The package's `apply_update.py` validates all 45 original files and checks for differing existing targets before copying anything. It accepts identical files for repeat installation, but aborts if an existing target differs. It does not edit the original archive, train a model, launch benchmark search, create a repository, or change visibility.

After applying, create/activate `.venv`, install with `python -m pip install -e .`, run the unit tests, frozen-result checker, original-file audit, and compilation check. Review the output and open `results/reference-replay/replay.html` locally. A Windows Explorer path for that page can be obtained with `wslpath -w "$PWD/results/reference-replay/replay.html"`.

Keep the repository private. The supplied materials' redistribution terms remain an open item. The two searches that were unresolved in the initial package were subsequently completed, followed by the minimum studies documented in `docs/RESULTS.md`. Do not use the historical paper's original claims as updated experiment results.

Create the new GitHub repository only after desktop checks pass. Suggested name: `asp-warehouse-planner`. Suggested description: `ASP warehouse robot planning with independent action replay, preserved Knowledge Representation coursework, checked examples, and bounded-search evidence.`

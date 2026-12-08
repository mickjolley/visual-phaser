# Implement feature in new-dev-rjs

> i want to implement this in hte new-dev-rjs branch
>
> User context
>
> Attachments:
> - Visual_Phaser_Fork_Implementation.md: `./docs/Visual_Phaser_Fork_Implementation.md`

<details><summary>51 previous messages</summary>

> I’ll read the implementation document and repository guidance, then make and verify the changes on `new-dev-rjs`.
>
> <details><summary>Explored a file, ran 7 commands</summary>
>
> <details><summary>Explored a file</summary>
>
> - Read `~/.codex/skills/graphify/SKILL.md`
>
> </details>
>
> - Ran `Get-Location; git status --short; git branch --show-current; rg --files -g AGENTS.md -g package.json -g '*Visual_Phaser*' -g '*lock*' -g README*`
>
> <details><summary>Explored a file</summary>
>
> - Read `./docs/Visual_Phaser_Fork_Implementation.md`
>
> </details>
>
> - Ran `rg --files -g '!__pycache__/**' -g '!*.docx' -g '!*.png' -g '!*.jpg'; git branch --list; Get-Content -Raw -LiteralPath README.md; Get-ChildItem -Path .. -Filter AGENTS.md; Get-ChildItem -Path . -Filter AGENTS.md -Recurse`
>
> - Ran `git remote -v; git rev-parse HEAD; git log -1 --oneline; python --version; Get-Content -Raw tests\conftest.py; Get-Content -Raw tests\test_genome_build.py; Get-Content -Raw VP_configV1.py; Get-Content LICENSE.txt -TotalCount 30; rg -n '^def |^class |SCALE_FACTOR|remove\(|\.save\(|read_csv|\.merge\(|__main__' Visual_Phaser.V1.3.2.py`
>
> - Ran `python -m pytest -q; Get-ChildItem -Force -Name; Test-Path graphify-out\graph.json; Get-Command python,graphify -ErrorAction SilentlyContinue | Select-Object Name,Source`
>
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 763`
>
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 437 -First 330`
>
> - Ran `Get-Content Visual_Phaser.V1.3.2.py -TotalCount 380`
>
> </details>
>
> The checkout is on `new_dev_rjs` (with underscores), and the supplied documents are untracked. I’ll preserve those files and create the requested `new-dev-rjs` branch from this checkout.
>
> The existing engine has the workbook overwrite, PNG cleanup, allele classification, and coordinate alignment issues described in the document. I’ll implement the fork incrementally and record which checks pass; Excel 2010 and 2024 certification will require actual tests on those versions.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `git switch -c new-dev-rjs; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 495 -First 268; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 792 -First 37`
> - Ran `python -c "import importlib.util; print({m: bool(importlib.util.find_spec(m)) for m in ['numpy','pandas','PIL','openpyxl','pytest','win32com']})"; Get-ItemProperty 'Registry::HKEY_CLASSES_ROOT\Excel.Application\CurVer' -ErrorAction SilentlyContinue; Get-Content .gitignore -ErrorAction SilentlyContinue`
> - Ran `"C:\\windows\\System32\\WindowsPowerShell\\v1.0\\powershell.exe" -Command 'git switch -c new-dev-rjs'`
>
> </details>
>
> Branch creation was denied because this workspace treats `.git` as read-only. I can continue preparing and testing changes, but I can’t place them on `new-dev-rjs` until that branch is checked out.
>
> The checkout is still on new_dev_rjs, and permission to create new-dev-rjs was declined. Should I implement on the existing new_dev_rjs branch, or will you switch to new-dev-rjs manually?
> - Use existing new_dev_rjs
> - I will switch branches manually
>
> <details><summary>Ran a command</summary>
>
> - Ran `python -m pytest --version`
>
> </details>
>
> **The checkout is still on new_dev_rjs, and permission to create new-dev-rjs was declined. Should I implement on the existing new_dev_rjs branch, or will you switch to new-dev-rjs manually?**
>
> Use existing new_dev_rjs
>
> <details><summary>Explored a file</summary>
>
> - Read `~/.codex/plugins/cache/ecc/ecc/2.2.3/skills/agent-self-evaluation/SKILL.md`
>
> </details>
>
> I’ll use `new_dev_rjs` as you confirmed. The six existing tests pass. The fork will preserve the current entry point and configuration GUI, with testable modules for ingestion, genetics, coordinates, and workbook updates. Existing workbooks will require Excel COM for append and realignment so manual workbook features can be preserved.
>
> <details><summary>Created 8 files, edited a file, ran 3 commands, searched the web</summary>
>
> Searched the web for `https://learn.microsoft.com/en-us/office/vba/api/excel.range.width`
>
> - Ran `Get-Content setup.py -TotalCount 100; rg -n 'config|SCALE_FACTOR|subprocess|Visual_Phaser' VP_Config_GUI.py | Select-Object -First 65; python -c "import numpy,pandas,PIL,openpyxl,pytest; print({m.__name__:m.__version__ for m in [numpy,pandas,PIL,openpyxl,pytest]})"; Get-FileHash Visual_Phaser.V1.3.2.py,min_map.txt,minmap\min_map.txt -Algorithm SHA256`
>
> - Ran `python -m venv --system-site-packages .venv`
>
> - Wrote `./.gitignore` (+8 -0)
> - Wrote `./AGENTS.md` (+8 -0)
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+31 -0)
> - Wrote `./requirements-dev.txt` (+2 -0)
> - Wrote `./requirements.txt` (+6 -0)
> - Wrote `./tests/fixtures/generate_baseline.py` (+43 -0)
>
> - Ran `python tests\fixtures\generate_baseline.py`
>
> - Wrote `./visual_phaser/__init__.py` (+3 -0)
> - Wrote `./visual_phaser/coordinates.py` (+86 -0)
> - Wrote `./visual_phaser/genetics.py` (+188 -0)
>
> </details>
>
> The baseline and source hashes are recorded. The new coordinate model uses one fixed physical axis per chromosome for sibling tracks, cousin tracks, rulers, and crossover suggestions. The genetics code now distinguishes unknown calls from observed matches and retains repair logs and short candidate intervals for review.
>
> <details><summary>Created 5 files, edited 3 files, ran a command</summary>
>
> - Wrote `./visual_phaser/ingestion.py` (+180 -0)
> - Wrote `./visual_phaser/project.py` (+83 -0)
> - Wrote `./visual_phaser/render.py` (+56 -0)
> - Wrote `./visual_phaser/workbook.py` (+223 -0)
> - Wrote `./visual_phaser/runner.py` (+257 -0)
> - Wrote `./VP_Config_GUI.py` (+1 -1)
> - Wrote `./VP_configV1.py` (+15 -1)
> - Wrote `./Visual_Phaser.V1.3.2.py` (+48 -8)
> - Ran `python -c "import win32com.client; app=win32com.client.DispatchEx('Excel.Application'); print('Excel version',app.Version,'build',app.Build); app.Quit()"`
>
> </details>
>
> The new fork path is connected to the existing entry point. It now stages workbook updates, retains backups, validates input and map data, and writes explicit comparison statuses and genomic candidate records.
>
> The local COM probe returned “Invalid class string,” so Excel automation is unavailable here. I’ll verify the genetics and offline workbook paths locally and provide an executable Windows integration test, while leaving Excel certification gates open.
>
> <details><summary>Created 6 files, edited 4 files, ran 7 commands</summary>
>
> - Wrote `./visual_phaser/genetics.py` (+2 -2)
> - Wrote `./visual_phaser/runner.py` (+1 -1)
> - Wrote `./visual_phaser/workbook.py` (+49 -17)
> - Ran `python -c "from pathlib import Path; p=Path('Visual_Phaser.V1.3.2.py'); s=p.read_text(encoding='utf-8'); p.write_text(s[:s.index('if False:')], encoding='utf-8')"`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./tests/synthetic.py` (+39 -0)
> - Wrote `./tests/test_fork_genetics.py` (+109 -0)
> - Wrote `./tests/test_fork_ingestion.py` (+66 -0)
> - Wrote `./tests/test_fork_workbook.py` (+145 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `git diff --stat; git status --short; Get-Content VP_Config_GUI.py | Select-Object -Skip 1035 -First 45`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 380 -First 57; Get-Content min_map.txt -TotalCount 4`
> - Wrote `./Visual_Phaser.V1.3.2.py` (+5 -7)
> - Wrote `./pytest.ini` (+4 -0)
> - Wrote `./tests/test_excel_integration.py` (+93 -0)
> - Wrote `./visual_phaser/runner.py` (+1 -1)
> - Wrote `./visual_phaser/workbook.py` (+22 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `git diff --check; .\.venv\Scripts\python.exe -m compileall -q visual_phaser Visual_Phaser.V1.3.2.py tests; Get-Content docs\IMPLEMENTATION_STATUS.md -Tail 10`
>
> </details>
>
> The expanded suite passes: 43 tests passed, with the Excel integration test explicitly skipped. Tests cover all 22 autosomes, candidate stability across resolution settings, duplicate and VCF handling, rollback after a failed file replacement, and repeated cousin imports. I’m checking the remaining workbook preservation cases and documenting the unverified Excel requirements.
>
> <details><summary>Created 8 files, edited 2 files, ran 7 commands</summary>
>
> - Wrote `./.github/workflows/tests.yml` (+16 -0)
> - Wrote `./requirements-tested-py312.txt` (+6 -0)
> - Wrote `./tests/test_fork_adapters.py` (+84 -0)
> - Wrote `./tools/benchmark_synthetic.py` (+35 -0)
> - Wrote `./visual_phaser/runner.py` (+5 -0)
> - Ran `python -c "from pathlib import Path; paths=[Path('VP_configV1.py'),Path('VP_Config_GUI.py'),Path('Visual_Phaser.V1.3.2.py')]; [(p.write_text(p.read_text(encoding='utf-8').rstrip()+'\n', encoding='utf-8', newline='')) for p in paths]"`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe tools\benchmark_synthetic.py`
> - Ran `git diff --check; git diff --stat; Get-FileHash tests\fixtures\legacy_golden.json,tests\fixtures\generate_baseline.py -Algorithm SHA256`
> - Ran `git ls-files --eol VP_configV1.py VP_Config_GUI.py Visual_Phaser.V1.3.2.py; git diff --numstat; git diff --ignore-space-at-eol -- VP_configV1.py | Select-Object -First 60`
> - Wrote `./CHANGELOG.md` (+20 -0)
> - Wrote `./README.md` (+79 -0)
> - Wrote `./docs/EXCEL_VERIFICATION.md` (+50 -0)
> - Wrote `./docs/MIGRATION.md` (+37 -0)
> - Wrote `./docs/TROUBLESHOOTING.md` (+42 -0)
> - Ran `python -c "from pathlib import Path; p=Path('VP_configV1.py'); p.write_bytes(p.read_text(encoding='utf-8').encode('utf-8').replace(b'\n',b'\r\n'))"`
> - Ran `.\.venv\Scripts\python.exe -c "import pandas as pd; from visual_phaser.genetics import validate_map; d=pd.read_csv('min_map.txt',sep='\t'); [validate_map(g.Position.to_numpy(),g.cM.to_numpy()) for _,g in d.groupby('Chromosome')]; print('Bundled map: all chromosome groups monotonic')"; git diff --numstat; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
>
> </details>
>
> The CLI smoke test and additional input-mode tests pass, bringing the suite to 49 passed and one Excel-only skip. The synthetic 22-autosome benchmark took 7.61 seconds and peaked at 16.1 MB of Python-tracked allocations; that does not establish whole-genome capacity.
>
> Two requested capabilities remain incomplete: a bundled, independently verified build-marker catalog and safe split/merge migration of existing manual workbook columns. BP edits and realignment are implemented, but column-count changes are rejected to protect manual work.
>
> <details><summary>Edited 10 files, ran 3 commands, searched the web</summary>
>
> - Wrote `./tests/fixtures/generate_baseline.py` (+2 -1)
> - Wrote `./tests/test_fork_adapters.py` (+1 -1)
> - Wrote `./tests/test_fork_workbook.py` (+1 -1)
> - Wrote `./visual_phaser/project.py` (+4 -1)
> - Wrote `./visual_phaser/runner.py` (+9 -1)
> - Wrote `./visual_phaser/workbook.py` (+8 -0)
>
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> Searched the web for `site.ncbi.nlm.nih.gov/snp rs3094315 GRCh37 752566 ...`
>
> - Wrote `./README.md` (+2 -2)
> - Wrote `./docs/TROUBLESHOOTING.md` (+5 -2)
> - Wrote `./tests/fixtures/generate_baseline.py` (+1 -1)
> - Wrote `./tests/test_fork_ingestion.py` (+10 -0)
> - Wrote `./visual_phaser/ingestion.py` (+11 -0)
>
> - Ran `.\.venv\Scripts\python.exe tests\fixtures\generate_baseline.py; Get-FileHash tests\fixtures\legacy_golden.json,tests\fixtures\generate_baseline.py -Algorithm SHA256`
>
> - Wrote `./visual_phaser/runner.py` (+5 -0)
> - Wrote `./visual_phaser/workbook.py` (+20 -7)
>
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> dna test files are in C:\temp\Visual-phaser
>
> I’ll use `C:\temp\Visual-phaser` for local input validation, keeping the source files unchanged and all DNA data local. Any generated reports will go under the repository’s ignored `local-output` folder.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Get-ChildItem -LiteralPath 'C:\temp\Visual-phaser' -File | Select-Object Name,Length,Extension; Get-ChildItem -LiteralPath 'C:\temp\Visual-phaser' -Directory | Select-Object Name`
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; import re; folder=Path(r'C:\temp\Visual-phaser'); [print(p.name, {'build_metadata': [line.strip() for line in p.open(encoding='utf-8-sig') if line.startswith('#') and re.search('build|assembly|reference', line, re.I)]}) for p in folder.glob('*.txt')]"`
>
> </details>
>
> The three MyHeritage files have no build/assembly comment. Are they GRCh37 (build 37), and are the three people siblings? I’ll continue checking parsing and reference markers while waiting.
>
> <details><summary>Created a file, edited a file, ran a command</summary>
>
> - Wrote `./tools/validate_local_inputs.py` (+59 -0)
> - Ran `.\.venv\Scripts\python.exe tools\validate_local_inputs.py 'C:\temp\Visual-phaser' --output local-output\input-validation.json`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+106 -3)
>
> </details>
>
> All three files reached normalization, but each was rejected because multiple marker IDs occur at the same position. I’ll check whether these are harmless aliases with agreeing calls or genuine conflicts, then adjust the resolver only where it can safely collapse them.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; from visual_phaser.ingestion import read_table; import pandas as pd; folder=Path(r'C:\temp\Visual-phaser'); files=sorted(folder.glob('*.txt')); [(lambda r,i: print({'kit':i, 'duplicate_position_rows':int(r.duplicated(['chromosome','position'],keep=False).sum()), 'conflicting_position_groups':int((r.assign(call=r[['allele1','allele2']].apply(lambda x: ''.join(sorted(x.astype(str).str.upper())),axis=1)).groupby(['chromosome','position']).call.nunique()>1).sum())}))(read_table(p)[0],i) for i,p in enumerate(files,1)]"`
> - Ran `Get-Content docs\IMPLEMENTATION_STATUS.md -Tail 8; git status --short`
>
> </details>
>
> **The three MyHeritage files have no build/assembly comment. Are they GRCh37 (build 37), and are the three people siblings? I’ll continue checking parsing and reference markers while waiting.**
>
> yes build 37 and siblings
>
> <details><summary>Ran a command</summary>
>
> - Ran `.\.venv\Scripts\python.exe -c "from importlib.metadata import version; print('pywin32',version('pywin32'))"`
>
> </details>
>
> Thanks for confirming they’re build 37 and siblings. I’ll use that declaration alongside the reference-marker checks and run local sibling comparisons once duplicate validation passes.
>
> <details><summary>Edited 4 files, ran 2 commands</summary>
>
> - Wrote `./requirements-tested-py312.txt` (+1 -0)
> - Wrote `./tests/test_fork_ingestion.py` (+12 -0)
> - Wrote `./tools/validate_local_inputs.py` (+2 -1)
> - Wrote `./visual_phaser/ingestion.py` (+15 -4)
> - Ran `Get-CimInstance Win32_Process -Filter "Name = 'python.exe'" | Where-Object { $_.CommandLine -like '*conflicting_position_groups*' -and $_.ExecutablePath -like '*visual-phaser\.venv\Scripts\python.exe' } | ForEach-Object { Stop-Process -Id $_.ProcessId }`
> - Ran `.\.venv\Scripts\python.exe tools\validate_local_inputs.py 'C:\temp\Visual-phaser' --build GRCh37 --output local-output\input-validation.json`
>
> </details>
>
> The first file has 31 positions where different marker IDs report conflicting calls. The default correctly rejects these. For local testing, should I treat each conflicted position as UNKNOWN, retaining an audit report and leaving the source files unchanged?
> - Treat conflicts as UNKNOWN
> - Keep strict rejection
>
> <details><summary>Edited 7 files, ran 4 commands</summary>
>
> - Wrote `./tests/test_fork_ingestion.py` (+4 -0)
> - Wrote `./tools/validate_local_inputs.py` (+4 -1)
> - Wrote `./visual_phaser/ingestion.py` (+21 -7)
> - Wrote `./visual_phaser/runner.py` (+3 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,StartTime,Path`
> - Ran `Stop-Process -Id 5900,10840 -ErrorAction SilentlyContinue`
> - Wrote `./README.md` (+5 -0)
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+10 -5)
> - Wrote `./docs/TROUBLESHOOTING.md` (+5 -3)
> - Ran `python -c "from pathlib import Path; p=Path('VP_configV1.py'); data=p.read_bytes(); marker=b'APPEND_POLICY ='; at=data.index(marker); data=data[:at]+b'DUPLICATE_POLICY = \'reject\'  # \'unknown\' explicitly masks conflicting loci and logs them.\r\n'+data[at:]; p.write_bytes(data)"`
>
> </details>
>
> Each file has 31 conflicted positions. The new resolver collapses agreeing aliases; the default still rejects genuine conflicts. The tests also cover an explicit UNKNOWN policy that rejects all calls at each conflicted position and logs it, without selecting a genotype. Full validation now reports 51 passed and one Excel-only skip.
>
> explain "**different marker IDs report conflicting calls**  "
>
> It means multiple rows refer to the same chromosome position but use different marker IDs, and their normalized calls differ. For example, `rsA: AG` and `rsB: GG` would disagree; `AG` and `GA` would agree.
>
> That doesn’t automatically mean a testing error. It can involve marker aliases, different variants at one position, or a called result alongside a missing call. I’ll check which cases account for the 31 positions in your files before recommending how to handle them.
>
> <details><summary>Created a file, ran 2 commands</summary>
>
> - Wrote `./tools/inspect_duplicate_loci.py` (+42 -0)
> - Ran `.\.venv\Scripts\python.exe tools\inspect_duplicate_loci.py 'C:\temp\Visual-phaser'`
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check; .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py`
>
> </details>
>
> I checked the actual records, and my earlier wording was too strong: **none of the three files has conflicting fully called SNP genotypes at those positions.** Each has 43 positions with multiple marker IDs; at 31, the difference is a called result alongside a missing or unsupported call.
>
> The parser was treating that absence of usable information as a contradiction. I’ll correct it to retain the unambiguous supported SNP observation, count the position once, and log the discarded duplicate. Genuine genotype disagreements will still be rejected.
>
> <details><summary>Created a file, edited 6 files, ran 5 commands</summary>
>
> - Wrote `./tests/test_fork_ingestion.py` (+21 -0)
> - Wrote `./visual_phaser/ingestion.py` (+31 -2)
> - Ran `.\.venv\Scripts\python.exe tools\validate_local_inputs.py 'C:\temp\Visual-phaser' --build GRCh37 --output local-output\input-validation.json`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./tools/run_local_siblings.py` (+50 -0)
> - Wrote `./visual_phaser/genetics.py` (+37 -0)
> - Wrote `./visual_phaser/ingestion.py` (+2 -2)
> - Wrote `./visual_phaser/runner.py` (+4 -2)
> - Ran `.\.venv\Scripts\python.exe tools\run_local_siblings.py 'C:\temp\Visual-phaser' --output local-output\siblings --build GRCh37 --backend offline`
> - Ran `rg -n 'rp_candidates_use|missing_id|segment_candidates' tests\test_fork_genetics.py tests\test_fork_ingestion.py; Get-Item local-output\siblings -ErrorAction SilentlyContinue | Select-Object Name`
> - Wrote `./README.md` (+3 -0)
> - Wrote `./tests/test_fork_genetics.py` (+12 -1)
> - Wrote `./tests/test_fork_ingestion.py` (+4 -3)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> All three files now load under the strict policy, with **zero unresolved genotype conflicts**. Each has about 605,800 retained markers, and the available reference marker matches build 37. No masking override was needed.
>
> The local sibling run is now processing all 22 autosomes. Its workbook will be labeled layout-unverified because Excel automation is unavailable here.
>
> <details><summary>Edited 2 files, ran 4 commands</summary>
>
> - Ran `Get-ChildItem -LiteralPath local-output\siblings -Force -ErrorAction SilentlyContinue | Select-Object Name,Length; Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64`
> - Ran `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+23 -9)
> - Wrote `./docs/TROUBLESHOOTING.md` (+4 -1)
> - Ran `git check-ignore local-output\input-validation.json local-output\siblings\local_siblings_reference.xlsx; Get-ChildItem -LiteralPath 'local-output\siblings\.vp-56j2zujq' -File -ErrorAction SilentlyContinue | Select-Object Name,Length | ConvertTo-Json -Compress`
> - Ran `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress; Get-ChildItem -LiteralPath local-output\siblings -Force -ErrorAction SilentlyContinue | Select-Object Name,Length | ConvertTo-Json -Compress`
>
> </details>
>
> All 66 sibling-pair/chromosome comparisons have completed. The program is still assembling the workbook and reports; the source DNA files are unchanged. The earlier UNKNOWN-policy choice is no longer needed for these files—the corrected parser handles the missing aliases under strict validation.
>
> <details><summary>Created 2 files, edited 3 files, ran 6 commands</summary>
>
> - Wrote `./tools/capture_legacy_workbook.py` (+40 -0)
> - Ran `.\.venv\Scripts\python.exe tools\capture_legacy_workbook.py`
> - Wrote `./tools/capture_legacy_workbook.py` (+7 -0)
> - Ran `.\.venv\Scripts\python.exe tools\capture_legacy_workbook.py`
> - Ran `Get-ChildItem -LiteralPath 'local-output\siblings\.vp-56j2zujq' -Force | Select-Object Name,Length | ConvertTo-Json -Compress; Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress; Get-FileHash tests\fixtures\legacy_workbook_structure.json -Algorithm SHA256`
> - Ran `Get-ChildItem -LiteralPath 'local-output\siblings\.vp-56j2zujq\.vp-images-69bp5oyj' -File | Measure-Object | Select-Object Count | ConvertTo-Json -Compress`
> - Wrote `./tests/test_fork_render.py` (+30 -0)
> - Wrote `./visual_phaser/render.py` (+31 -6)
> - Wrote `./visual_phaser/workbook.py` (+5 -3)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `Get-ChildItem -LiteralPath 'local-output\siblings\.vp-56j2zujq\.vp-images-69bp5oyj' -File -ErrorAction SilentlyContinue | Measure-Object | Select-Object Count | ConvertTo-Json -Compress; Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress`
>
> </details>
>
> The full-data run exposed an offline workbook bug: temporary image filenames could be reused between chromosomes. I’m correcting the names and rerunning workbook generation. I also reduced repeated interval scans during rendering; tests confirm the faster renderer produces identical pixels.
>
> <details><summary>Edited 4 files, ran 7 commands</summary>
>
> - Wrote `./tests/test_fork_workbook.py` (+27 -0)
> - Wrote `./visual_phaser/workbook.py` (+2 -2)
> - Ran `Stop-Process -Id 7228,8352 -ErrorAction SilentlyContinue
> $runStage = (Resolve-Path -LiteralPath 'local-output\siblings\.vp-56j2zujq').Path
> $allowedRunRoot = 'C:\Users\rjs\Documents\GitHub\visual-phaser\local-output\siblings'
> if ($runStage -ne (Join-Path $allowedRunRoot '.vp-56j2zujq')) { throw 'Unexpected cleanup target' }
> if ((Get-Item -LiteralPath $runStage).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing reparse-point cleanup' }
> Remove-Item -LiteralPath $runStage -Recurse -Force`
> - Ran `.\.venv\Scripts\python.exe tools\run_local_siblings.py 'C:\temp\Visual-phaser' --output local-output\siblings --build GRCh37 --backend offline`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check; Get-Item tests\fixtures\legacy_workbook_structure.json | Select-Object Length | ConvertTo-Json -Compress`
> - Wrote `./tests/test_fork_ingestion.py` (+7 -0)
> - Wrote `./visual_phaser/ingestion.py` (+7 -2)
> - Ran `python -c "from pathlib import Path; p=Path('VP_configV1.py'); d=p.read_bytes(); marker=b'DUPLICATE_POLICY ='; i=d.index(marker); p.write_bytes(d[:i]+b'RP_MIN_SNPS = 10  # Stable segment support for candidate edges; no cM reporting cutoff.\r\n'+d[i:])"`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress; Get-ChildItem -LiteralPath local-output\siblings -Force | Select-Object Name,Length | ConvertTo-Json -Compress`
>
> </details>
>
> The real-data run also showed that short IBS fluctuations can produce too many apparent crossover columns. I’m setting automatic suggestions to require 75 supporting SNPs, while retaining shorter evidence for inspection. This uses the existing FIR SNP support default without imposing the cousin-reporting cM cutoff.
>
> <details><summary>Created a file, edited 6 files, ran 6 commands</summary>
>
> - Wrote `./tests/test_fork_genetics.py` (+1 -1)
> - Wrote `./visual_phaser/genetics.py` (+1 -1)
> - Wrote `./visual_phaser/runner.py` (+2 -2)
> - Ran `python -c "from pathlib import Path; p=Path('VP_configV1.py'); p.write_bytes(p.read_bytes().replace(b'RP_MIN_SNPS = 10',b'RP_MIN_SNPS = 75'))"
> Stop-Process -Id 8460,1536 -ErrorAction SilentlyContinue
> $allowedRunRoot = 'C:\Users\rjs\Documents\GitHub\visual-phaser\local-output\siblings'
> if (Test-Path -LiteralPath 'local-output\siblings\.vp-1zpx1gi1') {
>     $runStage = (Resolve-Path -LiteralPath 'local-output\siblings\.vp-1zpx1gi1').Path
>     if ($runStage -ne (Join-Path $allowedRunRoot '.vp-1zpx1gi1')) { throw 'Unexpected cleanup target' }
>     if ((Get-Item -LiteralPath $runStage).Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Refusing reparse-point cleanup' }
>     Remove-Item -LiteralPath $runStage -Recurse -Force
> }`
> - Ran `.\.venv\Scripts\python.exe tools\run_local_siblings.py 'C:\temp\Visual-phaser' --output local-output\siblings-validated --build GRCh37 --backend offline`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `Get-Content visual_phaser\workbook.py | Select-Object -Skip 180 -First 60`
> - Wrote `./tests/test_boundary_mapping.py` (+48 -0)
> - Wrote `./visual_phaser/runner.py` (+1 -1)
> - Wrote `./visual_phaser/workbook.py` (+70 -15)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./tests/test_boundary_mapping.py` (+1 -0)
> - Wrote `./tests/test_excel_integration.py` (+32 -0)
> - Wrote `./visual_phaser/workbook.py` (+3 -3)
> - Ran `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress
> Get-ChildItem -LiteralPath local-output\siblings-validated -Force | Select-Object Name,Length | ConvertTo-Json -Compress
> Get-ChildItem -LiteralPath local-output\siblings-validated -Force -Directory | ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -Force -Directory | ForEach-Object { Get-ChildItem -LiteralPath $_.FullName -File | Measure-Object | Select-Object Count | ConvertTo-Json -Compress } }`
>
> </details>
>
> I’m finishing a check that separates missing-data gaps from crossover evidence. Gaps will remain visible and reviewable, but they won’t automatically create crossover columns. The synthetic suite now also covers explicit BP/column mappings for manual split and merge operations.
>
> <details><summary>Created a file, edited 10 files, ran 10 commands</summary>
>
> - Wrote `./tests/test_fork_genetics.py` (+11 -0)
> - Wrote `./visual_phaser/genetics.py` (+16 -3)
> - Wrote `./visual_phaser/runner.py` (+1 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./tools/rebuild_local_reference.py` (+80 -0)
> - Wrote `./visual_phaser/runner.py` (+1 -0)
> - Wrote `./visual_phaser/workbook.py` (+4 -0)
> - Ran `.\.venv\Scripts\python.exe tools\rebuild_local_reference.py local-output\siblings-validated\local_siblings_reference.xlsx --output local-output\siblings-final`
> - Ran `Get-ChildItem -LiteralPath local-output\siblings-validated -File | Select-Object Name,Length | ConvertTo-Json -Compress`
> - Ran `Get-ChildItem -LiteralPath local-output\siblings-final -Force -ErrorAction SilentlyContinue | Select-Object Name,Length | ConvertTo-Json -Compress; Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,CPU,PeakWorkingSet64 | ConvertTo-Json -Compress; rg -n 'split|merge|Stage A|historical|55 passed|reference|in progress' docs\IMPLEMENTATION_STATUS.md README.md docs\MIGRATION.md docs\EXCEL_VERIFICATION.md`
> - Ran `Get-ChildItem -LiteralPath local-output\siblings-final -Force -ErrorAction SilentlyContinue | Select-Object Name,Length | ConvertTo-Json -Compress; Get-Content README.md -TotalCount 85; Get-Content docs\MIGRATION.md -TotalCount 45`
> - Wrote `./README.md` (+10 -3)
> - Wrote `./docs/EXCEL_VERIFICATION.md` (+3 -1)
> - Wrote `./docs/MIGRATION.md` (+18 -4)
> - Wrote `./tests/test_fork_workbook.py` (+30 -0)
> - Wrote `./tools/rebuild_local_reference.py` (+4 -0)
> - Wrote `./tools/run_local_siblings.py` (+1 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; from visual_phaser.ingestion import sha256; from visual_phaser.project import validate_xlsx; from openpyxl import load_workbook; folder=Path(r'C:\temp\Visual-phaser'); files=sorted(folder.glob('*_raw_dna*.txt')); expected=json.loads(Path('local-output/input-validation.json').read_text()); assert [sha256(p) for p in files]==[r['sha256'] for r in expected]; mapping={'sibling-'+str(i):p.name for i,p in enumerate(files,1)}; roots=[Path('local-output/siblings-validated'),Path('local-output/siblings-final')]; [root.joinpath('kit-file-map.json').write_text(json.dumps(mapping,indent=2),encoding='utf-8') for root in roots]; target=roots[-1]/'local_siblings_reference.xlsx'; validate_xlsx(target); wb=load_workbook(target,read_only=True); assert sum(s.startswith('Chr') for s in wb.sheetnames)==22; assert wb['_VP_Metadata'].sheet_state=='veryHidden'; wb.close(); print('Verified 3 unchanged source files; final workbook has 22 autosomes and valid ZIP/OOXML metadata. Private kit mapping saved locally.')"`
> - Wrote `./tests/test_fork_genetics.py` (+7 -0)
> - Wrote `./visual_phaser/genetics.py` (+4 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check; .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py; git status --short`
> - Wrote `./tests/test_fork_workbook.py` (+1 -1)
> - Wrote `./tools/rebuild_local_reference.py` (+2 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> The local analysis and final offline reference are saved for all 22 autosomes. I verified that all three source DNA files are unchanged and that the workbook passes offline ZIP/OOXML checks. I’m finishing the status notes; Excel 2010/2024 layout and preservation tests remain unverified because COM is unavailable here.
>
> <details><summary>Edited 5 files, ran 3 commands</summary>
>
> - Ran `Get-Content VP_configV1.py -TotalCount 85; Get-Content local-output\siblings-final\reference-validation.json -TotalCount 15`
> - Wrote `./VP_configV1.py` (+16 -30)
> - Wrote `./tests/test_fork_adapters.py` (+18 -0)
> - Wrote `./tools/rebuild_local_reference.py` (+4 -0)
> - Wrote `./visual_phaser/runner.py` (+6 -0)
> - Wrote `./visual_phaser/workbook.py` (+3 -1)
> - Ran `python -c "from pathlib import Path; p=Path('VP_configV1.py'); p.write_bytes(p.read_text(encoding='utf-8').encode('utf-8').replace(b'\n',b'\r\n'))"`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> where is the output xlsx file
</details>

The latest workbook is here:

[Open local_siblings_reference.xlsx](./local-output/siblings-final/local_siblings_reference.xlsx)

It contains all 22 autosomes. Excel layout remains unverified because Excel COM is unavailable here.

> there appear to be far, far too many recombination points
>
> Also, how to do Ecel COM realignment?

<details><summary>2 previous messages</summary>

> Context compaction
>
> Source: automatic
> Status: completed
>
> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 8:33 PM.
</details>

> there appear to be far, far too many recombination points
> Also, how to do Ecel COM realignment?

<details><summary>4 previous messages</summary>

> I’ll check how the workbook selects recombination candidates and confirm the Excel COM realignment command.
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `rg -n "RP_MIN|segment_candidates|group_candidates|realign|argparse" visual_phaser/runner.py visual_phaser/genetics.py tools/rebuild_local_reference.py docs/MIGRATION.md README.md; Get-Content -LiteralPath C:/Users/rjs/.codex/skills/graphify/SKILL.md`
> - Ran `Get-Content visual_phaser/genetics.py | Select-Object -Skip 173 -First 110; Get-Content visual_phaser/runner.py | Select-Object -Skip 110 -First 30; Get-Content tools/rebuild_local_reference.py | Select-Object -First 95; Get-Content README.md | Select-Object -Skip 34 -First 40; Get-Content AGENTS.md`
> - Ran `Get-Content visual_phaser/runner.py | Select-Object -Skip 265 -First 35; Get-Content local-output/siblings-final/reference-validation.json | Select-Object -First 24; rg -n "def main|spec_from|argv|config" Visual_Phaser.V1.3.2.py | Select-Object -Last 15; Get-Content visual_phaser/genetics.py | Select-Object -Skip 65 -First 95; rg -n "RP|recombination|vot" docs/Visual_Phaser_Fork_Implementation.md | Select-Object -First 30`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -First 100; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Last 25; Get-Content visual_phaser/workbook.py | Select-Object -Skip 550 -First 25; Get-Content local-output/siblings-final/reference-validation.json | ConvertFrom-Json | ForEach-Object { ($_.chromosomes.PSObject.Properties.Value | Measure-Object -Property rp_columns -Sum).Sum }`
>
> </details>
>
> The workbook has 1,839 intervals across the 22 autosomes. The code is promoting segment endpoints into columns after a 75-marker support check, without requiring agreement between sibling comparisons. That makes the displayed boundaries too permissive; they should not be treated as confirmed crossovers.
>
> COM realignment only adjusts column widths and evidence graphics. It won’t reduce those boundaries. I’m preparing a configuration that targets your workbook so the command is ready to use.
>
> <details><summary>Ran a command</summary>
>
> - Ran `@'
> """Target the generated reference for Excel COM realignment."""
> from VP_configV1 import *
> from pathlib import Path
>
> WORKING_DIRECTORY = str(Path(__file__).resolve().parent)
> EXCEL_FILE_NAME = "local_siblings_reference"
> WORKBOOK_BACKEND = "com"
> '@ | Set-Content -LiteralPath local-output/siblings-final/realign_config.py -Encoding UTF8
> .\.venv\Scripts\python.exe -m py_compile local-output/siblings-final/realign_config.py`
>
> </details>
</details>

You’re right—the automatic boundary selection is too permissive. The workbook contains **1,839 intervals across 22 autosomes**. My implementation promotes segment endpoints supported by 75 markers into boundaries without requiring corroboration between sibling comparisons. Those are candidates, not confirmed recombination points. Increasing the marker threshold alone doesn’t adequately address that.

**Excel COM realignment adjusts geometry; it does not correct the excess boundaries.**

I created a configuration targeting your workbook. Save and close the workbook, then run this from the repository’s PowerShell terminal:

```powershell
.\.venv\Scripts\python.exe Visual_Phaser.V1.3.2.py local-output\siblings-final\realign_config.py --realign all
```

Use `--realign 1` for chromosome 1 only. The operation creates a backup and preserves manual haplotype cells.

Desktop Excel and pywin32 are required. The earlier Excel COM check failed with **“Invalid class string”**, so realignment remains unverified on this machine. The candidate-selection logic needs correction before this workbook is suitable for phasing.

> ignore COM for now
> the original functionality from the code needs to be working - it would set the RP points and assign each RP to one file/kit

<details><summary>18 previous messages</summary>

> I’ll trace the original RP detection and kit assignment, restore that behavior in the fork, and check it against the pinned upstream code.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `rg -n "def get_dplot|AUTO_REC|rnames|rps|ARP_TOLERANCE|AUTO_RP" Visual_Phaser.V1.3.2.py; Get-Content visual_phaser/runner.py | Select-Object -Skip 175 -First 85; rg -n "candidate_siblings|boundaries|votes" visual_phaser/workbook.py; Get-Content tools/capture_legacy_workbook.py | Select-Object -First 90`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 598 -First 64; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 793 -First 40; Get-Content visual_phaser/workbook.py | Select-Object -First 85; Get-Content visual_phaser/runner.py | Select-Object -First 113; Get-Content tools/run_local_siblings.py | Select-Object -First 95; rg -n 'RESOLUTION|ARP_TOLERANCE|HIR_CUTOFF|FIR_CUTOFF|SNP_MIN' VP_configV1.py`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 714 -First 51; Get-Content tests/test_fork_adapters.py | Select-Object -First 90; Get-Content visual_phaser/workbook.py | Select-Object -Skip 288 -First 22; Get-Content tests/test_fork_workbook.py | Select-Object -First 65; git status --short`
>
> </details>
>
> I found the difference. The original detects changes in the filtered HIR/FIR bars, groups nearby changes using `ARP_TOLERANCE`, then assigns each RP to the kit that appears most often in the contributing pairs. My replacement used many more segment endpoints and omitted the kit labels from the chromosome sheets.
>
> I’ll restore that selection and assignment behavior. Tied votes will follow the original’s deterministic choice, with the tie recorded for review.
>
> <details><summary>Created 2 files, edited 4 files, ran 6 commands</summary>
>
> - Wrote `./visual_phaser/recombination.py` (+72 -0)
> - Ran `Get-Content visual_phaser/coordinates.py | Select-Object -First 42; Get-Content tests/conftest.py | Select-Object -First 70; Get-Content tests/test_fork_adapters.py | Select-Object -Skip 85 -First 55`
> - Wrote `./tools/rebuild_local_reference.py` (+7 -7)
> - Wrote `./visual_phaser/runner.py` (+11 -9)
> - Wrote `./visual_phaser/workbook.py` (+8 -1)
> - Wrote `./tools/rebuild_local_reference.py` (+6 -0)
> - Wrote `./visual_phaser/workbook.py` (+8 -5)
> - Wrote `./tests/test_recombination.py` (+93 -0)
> - Wrote `./tools/rebuild_local_reference.py` (+2 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_recombination.py`
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/siblings-final/local_siblings_reference.xlsx --output local-output/siblings-restored-rps`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `Get-Content VP_configV1.py | Select-Object -Skip 38 -First 14; Get-Content docs/IMPLEMENTATION_STATUS.md | Select-Object -Last 55; rg -n "realign|candidates|rp_columns|rebuild" tests/test_fork_workbook.py | Select-Object -Last 20; Get-Content visual_phaser/workbook.py | Select-Object -Skip 140 -First 40`
> - Wrote `./README.md` (+10 -4)
> - Ran `@'
> from pathlib import Path
> p = Path('VP_configV1.py')
> s = p.read_text(encoding='utf-8')
> a = s.index('RESOLUTION: Legacy raster helper setting.')
> b = s.index('REPAIR_FILES:', a)
> s = s[:a] + '''RESOLUTION: Original marker-bin resolution for filtered-bar RP selection.
> Rendering continues to use the shared physical genomic axis.
>
> AUTO_REC_PNTS: Set automatic RP columns at filtered HIR/FIR bar changes.
>
> ARP_TOLERANCE: Original nearby-event grouping distance, multiplied by RESOLUTION
> in marker-bin units. Short unreported segments do not generate automatic columns.
>
> AUTO_RP_ASSIGN: Label each RP with the most-supported kit on the chromosome sheet.
> Distinct pairs vote; tied votes use the original first-kit choice and are flagged
> for review. These suggestions do not establish parental side or grandparent.
>
> ''' + s[b:]
> p.write_bytes(s.replace('\n', '\r\n').encode('utf-8'))
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
>
> The restored logic passes a comparison with the pinned upstream RP detector and assignment code. The tests also confirm that a kit shared by two contributing pairs receives the assignment, and that kit names containing hyphens work.
>
> The corrected workbook is generating now. It includes an **RP kit** row above the haplotype rows, plus assignments and vote details on **VP Candidates**.
>
> <details><summary>Edited 4 files, ran 3 commands</summary>
>
> - Ran `rg -n "GENETICS_PRESET|REPAIR_FILES" VP_configV1.py tests/synthetic.py README.md; Get-Content local-output/siblings-restored-rps/reference-validation.json | Select-Object -First 22; Get-Content tests/test_fork_workbook.py | Select-Object -Skip 75 -First 28; Get-Content visual_phaser/genetics.py | Select-Object -First 17`
> - Wrote `./tools/run_local_siblings.py` (+9 -2)
> - Wrote `./visual_phaser/runner.py` (+2 -2)
> - Ran `@'
> from pathlib import Path
> p = Path('VP_configV1.py')
> s = p.read_text(encoding='utf-8').replace("GENETICS_PRESET = 'improved'  # 'legacy' compares upstream genetic behavior only.", "GENETICS_PRESET = 'legacy'  # Original classifier/repair/scanner; 'improved' is opt-in.")
> p.write_bytes(s.replace('\n', '\r\n').encode('utf-8'))
> '@ | .\.venv\Scripts\python.exe -
> .\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output\siblings-original-functionality --build GRCh37 --backend offline --genetics-preset legacy`
> - Wrote `./README.md` (+1 -1)
> - Wrote `./tests/test_recombination.py` (+15 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> Restoring the RP selector alone still left extra boundaries because it was using my modified segment scanner. I’ve now restored the original classifier, repair and scanner as the default too, and am rerunning your three files with that full path.
>
> The new workbook will use the file-derived kit names for RP labels. The modified genetics remain available through the explicit `improved` preset.
>
> <details><summary>Edited 4 files, ran 7 commands</summary>
>
> - Ran `rg -n "reported|segments" visual_phaser/render.py; Get-Content docs/IMPLEMENTATION_STATUS.md | Select-Object -First 90; Get-Content README.md | Select-Object -Skip 76 -First 14; Get-Content VP_configV1.py | Select-Object -Skip 125 -First 25`
> - Wrote `./README.md` (+2 -2)
> - Wrote `./tests/test_recombination.py` (+2 -2)
> - Wrote `./tools/rebuild_local_reference.py` (+1 -1)
> - Wrote `./visual_phaser/runner.py` (+1 -1)
> - Ran ``@'
> from pathlib import Path
> p = Path('docs/IMPLEMENTATION_STATUS.md')
> s = p.read_text(encoding='utf-8')
> s = s.replace('historical upstream workbook structural golden remains outstanding', 'pinned upstream workbook structural snapshot captured in tests/fixtures/legacy_workbook_structure.json')
> s = s.replace('automatic manual-column split/merge migration is not implemented and is explicitly rejected', 'explicit native Excel split/merge boundary mapping implemented; actual Excel verification pending')
> s = s.replace('**55 passed, 1 skipped** (15.74 s)', '**74 passed, 1 skipped** (latest restoration suite; timing recorded in tool output)')
> s = s.replace('segment-based crossover candidates:', 'original filtered-bar RP selection and kit assignment:')
> s = s.replace('RESOLUTION/ARP_TOLERANCE and\n  SCALE_FACTOR do not change genetic candidates or new workbook coordinates.', 'RESOLUTION/ARP_TOLERANCE control the restored upstream RP selection.\n  SCALE_FACTOR does not control the shared physical genomic axis.')
> s = s.replace('## Intended legacy differences', '## Improved preset and workbook differences\n\nThe original genetics are now the default, per user instruction. The following\ngenetic changes apply only to the explicit improved preset. Workbook and ingestion\nsafety changes remain active in both presets.')
> s = s.replace('The explicit legacy preset retains upstream', 'The default legacy preset retains upstream')
> s = s.replace('2. Implement and validate reviewed split/merge migration of manual columns.\n   Current code accepts explicit BP edits with stable IDs but rejects count/order\n   changes; no silent manual block remapping occurs.', '2. Verify the implemented explicit native Excel split/merge mapping workflow\n   with actual Excel; pure mapping validation tests pass.')
> a = s.index('The full local 22-autosome offline sibling run is in progress')
> s = s[:a] + '''The full local 22-autosome offline sibling run completed (66 comparisons,
> 294.75 seconds), followed by a new offline reference (83.57 seconds). Both are
> retained under ignored local-output/. Source DNA hashes were rechecked unchanged.
> Workbook ZIP and read-only reopen checks passed; offline geometry is UNVERIFIED.
> No raw genotypes are written to tracked fixtures or sent externally.
>
> ## Original RP functionality restoration
>
> The user reported excessive RP columns and requested the original RP/kit behavior.
> The replacement segment-edge selection was too permissive and did not place kit
> assignments on chromosome sheets. `recombination.py` now selects filtered HIR/FIR
> bar transitions using upstream marker-bin resolution and strict ARP_TOLERANCE
> suppression. Distinct contributing pairs vote for kits; tied votes retain the
> original deterministic first-kit choice and explicitly record ambiguity.
> Automatic assignments appear in the RP kit row and VP Candidates. Short evidence
> remains in track diagnostics but does not generate automatic columns. Physical
> BP coordinates remain explicit and are used by the shared rendering transform.
> GENETICS_PRESET defaults to legacy again; improved genetics remain opt-in.
> The restoration intentionally supersedes the implementation document's requirement
> that nearby candidates never be suppressed, following the user's later instruction.
> The retained track diagnostics remain available for independent review.
>
> Regression tests extract the original functions from the pinned Git object and
> compare actual bar detection and workbook assignment. Tests cover kit IDs with
> hyphens, shared-kit voting, disabled assignment/detection, default upstream genetics,
> and visible workbook kit labels. Excel COM is deferred per user instruction.
> '''
> p.write_text(s, encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -``
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
> .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py`
> - Ran `rg -n "def repair_files|legacy_repair|legacy_scan" Visual_Phaser.V1.3.2.py; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 385 -First 60; Get-Content docs/IMPLEMENTATION_STATUS.md | Select-Object -Skip 95 -First 24`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 563 -First 34; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 455 -First 105`
> - Ran `@'
> from pathlib import Path
> p = Path('docs/IMPLEMENTATION_STATUS.md')
> s = p.read_text(encoding='utf-8').replace('**74 passed, 1 skipped** (latest restoration suite; timing recorded in tool output)', '**74 passed, 1 skipped** (20.66 s)')
> s = s.replace('| VP-15 | genetics.transitions/group_candidates; candidate_ties_close_events | No pixel suppression |', '| VP-15 | recombination.select_recombination_points; pinned upstream regression | Original tolerance suppression restored per user instruction; track diagnostics retained |')
> s = s.replace('| VP-16 | genetics.group_candidates; candidate_ties_close_events | Distinct-pair votes and ties retained |', '| VP-16 | recombination.select_recombination_points; pinned upstream and shared-kit tests | Distinct-pair votes, one visible kit assignment, explicit tied-choice audit |')
> s = s.replace('4. Run fresh-install Python support matrix, historical structural workbook parity\n   and realistic whole-genome performance/peak working-set measurements before release.', '4. Run fresh-install Python support matrix and broader realistic whole-genome\n   performance/peak working-set measurements before release. The pinned historical\n   workbook structural snapshot is captured; historical hyphenated-label parsing\n   failed upstream and is fixed in the fork.')
> p.write_text(s, encoding='utf-8')
> p = Path('CHANGELOG.md')
> s = p.read_text(encoding='utf-8')
> s += '''\nOriginal functionality restoration: default to upstream classifier, repair and\nscanner; select RPs from filtered HIR/FIR bar transitions with original resolution\nand tolerance controls. Display one kit assignment per RP above the manual rows;\nretain pair votes and tied-choice audit on VP Candidates. Preserve subthreshold\nsegment evidence in diagnostics without creating automatic columns.\n'''
> p.write_text(s, encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `Get-Process python | Select-Object Id,CPU,StartTime,WorkingSet64; Get-Content visual_phaser/ingestion.py | Select-Object -Skip 410 -First 48; Get-Content visual_phaser/render.py | Select-Object -Skip 65 -First 70`
>
> </details>
>
> The full suite passes: **74 tests passed**, with the Excel test skipped. The rerun has completed all three chromosome 1 comparisons and is continuing through the remaining autosomes.
>
> This run uses the original genetics and RP logic. I’ll check the final boundary count and kit labels before linking the workbook.
>
> <details><summary>Edited a file, ran 3 commands</summary>
>
> - Ran `Get-Item min_map.txt | Select-Object Length; rg -n 'def state_intervals|def genetic_position' visual_phaser/render.py visual_phaser/genetics.py; Get-Content visual_phaser/render.py | Select-Object -First 35; Get-Content visual_phaser/genetics.py | Select-Object -Skip 22 -First 22; rg -n 'def merge_pair|def apply_conditions_vectorized' visual_phaser/ingestion.py Visual_Phaser.V1.3.2.py`
> - Ran `Get-Content visual_phaser/ingestion.py | Select-Object -Skip 244 -First 32; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 363 -First 18; Get-Content visual_phaser/genetics.py | Select-Object -Skip 115 -First 12`
> - Wrote `./tests/test_recombination.py` (+8 -5)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_recombination.py`
>
> </details>
>
> The upstream comparison now covers both a unique kit winner and a tied vote; both match the original behavior. The full-data rerun is still progressing, but it’s slower than expected. I’m checking the bottleneck while it continues.
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `@'
> import importlib.util, time
> import numpy as np, pandas as pd
> spec=importlib.util.spec_from_file_location('vp', 'Visual_Phaser.V1.3.2.py')
> vp=importlib.util.module_from_spec(spec); spec.loader.exec_module(vp)
> f=pd.DataFrame({'position':np.arange(45000)*5000,'match':np.resize(['limegreen','yellow','crimson','yellow'],45000)})
> t=time.perf_counter(); b=f['match'].copy(); f=vp.legacy_repair(f,75,1000); print('repair',time.perf_counter()-t,flush=True)
> t=time.perf_counter(); log=[i for i in range(len(f)) if b.iloc[i] != f['match'].iloc[i]]; print('log',time.perf_counter()-t,flush=True)
> from visual_phaser.genetics import scan
> t=time.perf_counter(); scan(f,1,7,1,200,75,1000,np.array([0,249250621]),np.array([0,250])); print('improved scan',time.perf_counter()-t,flush=True)
> t=time.perf_counter(); vp.legacy_scan(f,1,7,1,200,75,1000,np.array([0,249250621]),np.array([0,250])); print('legacy scan',time.perf_counter()-t,flush=True)
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `@'
> import importlib.util,time
> import numpy as np,pandas as pd
> from visual_phaser.project import read_metadata
> from visual_phaser.genetics import scan
> p=read_metadata('local-output/siblings-final/local_siblings_reference.xlsx')
> f=pd.DataFrame(next(iter(p['chromosomes']['1']['tracks'].values()))['raw_states'],columns=['position','match'])
> spec=importlib.util.spec_from_file_location('vp','Visual_Phaser.V1.3.2.py'); vp=importlib.util.module_from_spec(spec); spec.loader.exec_module(vp)
> m=pd.read_csv('min_map.txt',sep='\t'); m=m[m.Chromosome==1]; args=(1,7,1,200,75,1000,m.Position.to_numpy(),m.cM.to_numpy())
> t=time.perf_counter(); f=vp.legacy_repair(f,75,1000); print('actual repair seconds',time.perf_counter()-t,flush=True)
> t=time.perf_counter(); scan(f,*args); print('actual discarded improved scan seconds',time.perf_counter()-t,flush=True)
> t=time.perf_counter(); vp.legacy_scan(f,*args); print('actual legacy scan seconds',time.perf_counter()-t,flush=True)
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `Get-Process python | Select-Object Id,CPU,WorkingSet64`
> - Ran `@'
> import importlib.util,cProfile,pstats
> import pandas as pd
> from types import SimpleNamespace
> from visual_phaser.runner import compare_pair
> from visual_phaser.project import read_metadata
> import VP_configV1 as cfg
> p=read_metadata('local-output/siblings-final/local_siblings_reference.xlsx')
> rows=next(iter(p['chromosomes']['1']['tracks'].values()))['raw_states']
> a=pd.DataFrame({'rsid':['s'+str(i) for i in range(len(rows))], 'chromosome':1,'position':[r[0] for r in rows], 'allele1':'A','allele2':'A'})
> b=a.copy(); b['allele1']=['G' if s=='crimson' else 'A' for _,s in rows]; b['allele2']=['A' if s=='limegreen' else 'G' for _,s in rows]
> spec=importlib.util.spec_from_file_location('vp','Visual_Phaser.V1.3.2.py'); vp=importlib.util.module_from_spec(spec); spec.loader.exec_module(vp)
> m=pd.read_csv('min_map.txt',sep='\t'); m=m[m.Chromosome==1]
> prof=cProfile.Profile(); prof.enable(); compare_pair(('a','b'),1,{'a':a,'b':b},cfg,m.Position.to_numpy(),m.cM.to_numpy(),vp); prof.disable(); pstats.Stats(prof).sort_stats('cumtime').print_stats(12)
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
>
> All three comparisons are complete through chromosome 3. The restored path now uses the original reported HIR/FIR segments for RP detection and writes one kit label per selected point. I’m keeping the earlier workbooks intact and saving this run in a new folder.
>
> <details><summary>Edited a file, ran a command</summary>
>
> - Wrote `./visual_phaser/runner.py` (+7 -5)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> Profiling found unnecessary work in my adapter: it was reading pandas cells one at a time to record repairs and running the modified scanner before discarding its results. I’ve removed both without changing the original genetics. I’ll restart the unfinished run with those fixes.
>
> <details><summary>Edited a file, ran 5 commands</summary>
>
> - Ran `Get-Process -Id 8616 | Select-Object Id,ProcessName,StartTime
> Stop-Process -Id 8616
> Test-Path -LiteralPath local-output/siblings-original-functionality/local_siblings_reference.xlsx`
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output\siblings-original-functionality --build GRCh37 --backend offline --genetics-preset legacy`
> - Ran `Get-Content tests/synthetic.py | Select-Object -First 52; Get-Content .gitignore | Select-Object -Last 14`
> - Wrote `./tests/test_recombination.py` (+20 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_recombination.py`
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8').replace('**74 passed, 1 skipped** (20.66 s)', '**75 passed, 1 skipped** (20.09 s), followed by all six focused RP/repair regression tests passing (2.00 s)')
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -
> git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
> .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py`
>
> </details>
>
> The faster run has reached chromosome 21. The RP kit labels use **Diane, Ray and Tom**, matching the input filenames. The remaining work is to finish the workbook and verify that every interior RP has its expected label.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `rg -n '"path"|"file"|sha256|source' visual_phaser/ingestion.py | Select-Object -Last 15; Get-ChildItem -LiteralPath local-output/siblings-original-functionality -Force | Select-Object Name,Length`
> - Ran `@'
> import json
> from pathlib import Path
> from openpyxl import load_workbook
> from visual_phaser.project import read_metadata, validate_xlsx
> from visual_phaser.ingestion import sha256
> folder=Path('local-output/siblings-original-functionality')
> path=folder/'local_siblings_reference.xlsx'
> validate_xlsx(path)
> p=read_metadata(path)
> wb=load_workbook(path,read_only=True)
> counts={}
> try:
>     assert len(p['chromosomes'])==22
>     for chrom,d in p['chromosomes'].items():
>         selected={c['boundary_bp']:c for c in d['candidates']}
>         assert len(selected)==len(d['boundaries'])-2
>         ws=wb['Chr'+chrom]
>         row=list(ws.iter_rows(min_row=d['manual_start']-1,max_row=d['manual_start']-1,values_only=True))[0]
>         assert row[6]=='RP kit'
>         for i,bp in enumerate(d['boundaries'][1:-1]):
>             assert selected[bp]['assigned_kit'] in p['siblings']
>             assert row[7+i]==selected[bp]['assigned_kit']
>         counts[chrom]=len(selected)
> finally:
>     wb.close()
> mapping=json.loads((folder/'kit-file-map.json').read_text())
> assert all(sha256(Path('C:/temp/Visual-phaser')/filename)==p['kits'][kit]['sha256'] for kit,filename in mapping.items())
> record={'autosomes':22,'selected_rps':sum(counts.values()),'rp_intervals':sum(counts.values())+22,'all_rps_have_visible_kit_labels':True,'source_hashes_unchanged':True,'rp_counts_by_chromosome':counts,'tied_assignments':sum('tied vote' in c['ambiguity'] for d in p['chromosomes'].values() for c in d['candidates'])}
> (folder/'rp-validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
> print(json.dumps(record))
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s+='''\nThe restored full local run completed in 89.37 seconds under ignored\nlocal-output/siblings-original-functionality/. All 66 comparisons completed with\nOK status. The workbook has 253 selected interior RPs (275 intervals across 22\nautosomes), each with a verified visible kit label. There are 81 tied assignments,\nflagged for review while preserving the original deterministic first-kit choice.\nZIP validation, read-only workbook reopen, all assignment-cell checks and original\nsource-file SHA256 comparisons passed. Source DNA remains unchanged.\nThe preceding 1,839-interval reference is retained and superseded by this run.\n'''
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

Restored the original genetics, RP selection and kit assignment on `new_dev_rjs`.

[Open the corrected workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-original-functionality/local_siblings_reference.xlsx)

- **253 RPs** across all 22 autosomes.
- Each has a **Diane, Ray or Tom** label in the **RP kit** row.
- 81 tied votes follow the original choice and are flagged on **VP Candidates**.

Verified every RP label and confirmed the source DNA files are unchanged. Regression tests pass.


<details><summary>4 previous messages</summary>

> I’ll check whether the workbook has a file-access problem or whether the link is opening it incorrectly.
>
> <details><summary>Explored a file, ran 3 commands</summary>
>
> - Ran `Get-Item -LiteralPath local-output/siblings-original-functionality/local_siblings_reference.xlsx | Select-Object FullName,Length,Attributes
> Get-Acl -LiteralPath local-output/siblings-original-functionality/local_siblings_reference.xlsx | Format-List Owner,AccessToString
> .\.venv\Scripts\python.exe -c "from visual_phaser.project import validate_xlsx; validate_xlsx('local-output/siblings-original-functionality/local_siblings_reference.xlsx'); print('Workbook readable; ZIP validation passed')"`
>
> - Ran `Get-Acl -LiteralPath local-output/siblings-original-functionality | Format-List Owner,AccessToString
> Get-Acl -LiteralPath README.md | Format-List Owner,AccessToString
> whoami`
>
> - Ran `Get-Content visual_phaser/project.py | Select-Object -Skip 85 -First 125`
>
> <details><summary>Explored a file</summary>
>
> - Read `./visual_phaser/project.py`
>
> </details>
>
> </details>
>
> I found the cause: the workbook’s Windows permissions allow the sandbox account to open it but exclude your normal account. I’ll restore your access and fix the output staging step so future workbooks inherit the destination folder’s permissions.
>
> <details><summary>Edited 2 files, ran 3 commands</summary>
>
> - Ran `icacls local-output\siblings-original-functionality\local_siblings_reference.xlsx /grant 'RJLENOVO\rjs:(M)'`
> - Wrote `./visual_phaser/project.py` (+7 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_workbook.py`
> - Wrote `./tests/test_fork_workbook.py` (+24 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_workbook.py::test_published_output_inherits_destination_read_access
> icacls local-output\siblings-original-functionality\local_siblings_reference.xlsx`
>
> </details>
</details>

Fixed—the workbook’s Windows permissions were blocking your account.

[Open the corrected workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-original-functionality/local_siblings_reference.xlsx)

I also fixed permission inheritance for future outputs. Workbook and permission tests pass.

> the graphics and columns for columns H and above should be multiple times wider. In VP_configV1.py is now RESOLUTION = 5
>
> the graphic-per segment is not desired; there should be one pair per person, per chromosome
>
> the top scale graphic is missing

<details><summary>9 previous messages</summary>

> I’ll check the active configuration and workbook renderer, then widen the tracks from column H onward, replace the per-segment graphics with continuous pair tracks, and restore the top scale graphic.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `Get-Content visual_phaser/render.py; Get-Content visual_phaser/workbook.py | Select-Object -First 165; rg -n 'RESOLUTION|TRACK_WIDTH|SCALE_ON|GENETICS_PRESET' VP_configV1.py executable_py2exe/VP_Config_GUI/VP_configV1.py; Get-Content AGENTS.md`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 760 -First 34; Get-Content visual_phaser/workbook.py | Select-Object -Skip 267 -First 86; rg -n 'track_width|freeze|scale_on' visual_phaser/runner.py; Get-Content tests/test_fork_render.py; Get-Content tools/rebuild_local_reference.py | Select-Object -First 115; Get-Content VP_Config_GUI.py | Select-Object -First 60`
> - Ran `Get-Content visual_phaser/coordinates.py | Select-Object -Skip 40 -First 24; Get-Content tests/test_fork_workbook.py | Select-Object -Skip 160 -First 57; rg -n 'images|media|drawing|colOff|rowOff' tests/test_fork_workbook.py tests/test_excel_integration.py; Get-Content VP_Config_Resources.py | Select-Object -First 28; Get-Content executable_py2exe/VP_Config_GUI/VP_configV1.py | Select-Object -Skip 180 -First 20`
>
> </details>
>
> The active packaged config has `RESOLUTION = 5`, but the root config and renderer still use a fixed 750-point width. I’ll make resolution 5 produce tracks five times wider by default, with one continuous two-band image per comparison and an Mb ruler above it.
>
> I’ll generate a new workbook so the current one remains available.
>
> <details><summary>Edited 6 files, ran 5 commands</summary>
>
> - Wrote `./visual_phaser/render.py` (+51 -11)
> - Ran `Get-Content requirements.txt; Get-Content tests/test_fork_workbook.py | Select-Object -Skip 135 -First 25; Get-Content visual_phaser/runner.py | Select-Object -Skip 136 -First 19`
> - Wrote `./visual_phaser/workbook.py` (+23 -11)
> - Wrote `./tools/rebuild_local_reference.py` (+5 -0)
> - Wrote `./visual_phaser/runner.py` (+2 -1)
> - Wrote `./visual_phaser/workbook.py` (+13 -9)
> - Ran `@'
> from pathlib import Path
> p=Path('VP_configV1.py')
> s=p.read_text(encoding='utf-8').replace('RESOLUTION = 1\n', 'RESOLUTION = 5\n')
> s=s.replace('RESOLUTION: Original marker-bin resolution for filtered-bar RP selection.\nRendering continues to use the shared physical genomic axis.', 'RESOLUTION: Original marker-bin resolution and track width multiplier.\nAt 5, chromosome tracks are five times wider than resolution 1.\nTRACK_WIDTH_PT is the base width in points at resolution 1.')
> p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
> '@ | .\.venv\Scripts\python.exe -`
> - Wrote `./tests/test_fork_render.py` (+19 -1)
> - Wrote `./tests/test_fork_workbook.py` (+5 -4)
> - Wrote `./tests/test_fork_workbook.py` (+27 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/siblings-original-functionality/local_siblings_reference.xlsx --output local-output/siblings-wide-tracks --resolution 5`
> - Ran `git diff --stat; rg -n 'tile|piecewise|TRACK_WIDTH|RESOLUTION' README.md docs/MIGRATION.md docs/EXCEL_VERIFICATION.md VP_Config_GUI.py VP_Config_Resources.py | Select-Object -First 28`
>
> </details>
>
> The renderer now creates one continuous two-band image per sibling comparison and a separate top ruler, all aligned to the RP columns. The new workbook is generating at resolution 5.
>
> Excel’s maximum column width can limit the enlargement of very wide RP intervals; the graphics follow those column widths so the scale stays aligned.
>
> <details><summary>Edited 2 files, ran a command</summary>
>
> - Wrote `./README.md` (+10 -2)
> - Wrote `./VP_Config_GUI.py` (+1 -1)
> - Ran `@'
> import json
> from pathlib import Path
> from io import BytesIO
> from collections import Counter
> from openpyxl import load_workbook
> from PIL import Image,ImageDraw
> from visual_phaser.project import read_metadata,validate_xlsx
> folder=Path('local-output/siblings-wide-tracks'); path=folder/'local_siblings_reference.xlsx'
> validate_xlsx(path); p=read_metadata(path); w=load_workbook(path)
> media_count=0; capped=0
> for chrom,d in p['chromosomes'].items():
>     ws=w['Chr'+chrom]; shown=[t for t in d['tracks'].values() if t.get('display',True)]
>     assert len(ws._images)==len(shown)+1
>     assert Counter(im.anchor._from.row+1 for im in ws._images)==Counter([1]+[t['row'] for t in shown])
>     assert all(im.anchor._from.col==7 and im.anchor.to.col==7+len(d['boundaries'])-1 for im in ws._images)
>     media_count+=len(ws._images)
>     capped+=sum(dim.width==255 for key,dim in ws.column_dimensions.items() if dim.min and dim.min>=8)
> ws=w['Chr1']; preview=Image.new('RGB',(1600,4*50),'white'); draw=ImageDraw.Draw(preview)
> for i,im in enumerate(ws._images):
>     with Image.open(BytesIO(im._data())) as pic:
>         preview.paste(pic.crop((0,0,min(1400,pic.width),35)),(200,i*50))
>     draw.text((5,i*50+5),'Scale (Mb)' if i==0 else list(p['chromosomes']['1']['tracks'].values())[i-1]['label'],fill='black')
> preview.save(folder/'preview-chr1.png'); w.close()
> record={'autosomes':len(p['chromosomes']),'resolution':p['display_resolution'],'requested_width_pt':p['track_width_pt'],'pair_images':media_count-22,'scale_images':22,'selected_rps':sum(len(d['boundaries'])-2 for d in p['chromosomes'].values()),'columns_at_excel_max':capped,'one_continuous_image_per_comparison':True}
> (folder/'graphics-validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8'); print(json.dumps(record))
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
>
> Viewed an image
>
> The new workbook is ready. I verified **66 continuous comparison images and 22 top rulers** across all autosomes, and inspected a chromosome 1 preview to check the ruler and bands.
>
> The suite passes: **79 tests passed**, with the Excel integration test skipped. Five columns reached Excel’s maximum width; the remaining columns use the requested wider layout.
>
> <details><summary>Ran a command</summary>
>
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s+='''\n## Wide continuous graphics and top scale\n\nPer user instruction, chromosome graphics are now continuous: one two-band PNG\nper comparison and one top Mb ruler when SCALE_ON is enabled. They share a\npiecewise BP-to-column mapping, including any capped offline column widths.\nRESOLUTION multiplies the base TRACK_WIDTH_PT and still controls original RP\nmarker bins. Root RESOLUTION is now 5, matching the user's active packaged\nconfiguration. At the 750-point base this requests a 3,750-point chromosome.\nExcel's 255-character per-column maximum can cap unusually wide intervals.\nManual independent column-width edits require graphics regeneration because\nExcel cannot warp a single image's internal positions automatically.\n\nA new reference under ignored local-output/siblings-wide-tracks contains 66 pair\nimages and 22 rulers across all autosomes. Every image spans H through the final\nRP column. Five columns reached the Excel width maximum. Resolution-5 RP selection\nproduces 252 interior points. The earlier workbook remains untouched. The\nreference notice explicitly says manual work remains in the source workbook.\nZIP/reopen checks, image counts/anchors and a rendered chromosome preview passed.\nFull suite: 79 passed, 1 skipped (51.36 s); the skip is actual Excel integration.\n'''
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -
> git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
> icacls local-output\siblings-wide-tracks\local_siblings_reference.xlsx`
>
> </details>
</details>

[Open the updated workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-wide-tracks/local_siblings_reference.xlsx)

- Wider graphics and columns H onward using `RESOLUTION = 5`.
- One continuous two-band graphic per comparison, per chromosome.
- Top Mb scale restored.

The previous workbook is preserved. Tests: **79 passed, 1 skipped**.

> you changed the row-pair  order on each sheet
> it is
> Diane - Ray
> Diane - Tom
> Ray - Tom
>
> and should be
> Diane - Tom
> Diane - Ray
> Tom - Ray

<details><summary>2 previous messages</summary>

> I’ll change the comparison order to Diane–Tom, Diane–Ray, Tom–Ray, and generate an updated workbook.
>
> <details><summary>Edited 2 files, ran 7 commands</summary>
>
> - Ran `rg -n 'SIBLINGS|KIT_FILES' VP_configV1.py executable_py2exe/VP_Config_GUI/VP_configV1.py; Get-Content tools/run_local_siblings.py | Select-Object -First 80; Get-Content visual_phaser/genetics.py | Select-Object -Skip 155 -First 17; Get-Content tools/rebuild_local_reference.py | Select-Object -Skip 23 -First 26`
> - Ran `rg -A3 -n 'def pair_id' visual_phaser/genetics.py; Get-Content visual_phaser/runner.py | Select-Object -Skip 34 -First 18`
> - Wrote `./tools/rebuild_local_reference.py` (+20 -1)
> - Wrote `./tools/run_local_siblings.py` (+5 -1)
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/siblings-wide-tracks/local_siblings_reference.xlsx --output local-output/siblings-ordered-tracks --resolution 5 --siblings Diane Tom Ray`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `@'
> from pathlib import Path
> from openpyxl import load_workbook
> from visual_phaser.project import read_metadata,validate_xlsx
> source=Path('local-output/siblings-wide-tracks/local_siblings_reference.xlsx')
> target=Path('local-output/siblings-ordered-tracks/local_siblings_reference.xlsx')
> a,b=read_metadata(source),read_metadata(target)
> validate_xlsx(target); w=load_workbook(target,read_only=True)
> expected=['Diane - Tom','Diane - Ray','Tom - Ray']
> for chrom,d in b['chromosomes'].items():
>     old=a['chromosomes'][chrom]
>     assert d['boundaries']==old['boundaries']
>     assert [c.get('assigned_kit') for c in d['candidates']]==[c.get('assigned_kit') for c in old['candidates']]
>     assert [w['Chr'+chrom].cell(t['row'],7).value for t in d['tracks'].values()]==expected
>     assert all(t['segments']==old['tracks'][key]['segments'] for key,t in d['tracks'].items())
> w.close(); print('Verified requested pair order on all 22 chromosome sheets; segment evidence, RPs and kit assignments unchanged.')
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `Get-ChildItem -LiteralPath local-output -Filter '*.xlsx' -Recurse | Select-Object FullName; Get-ChildItem -LiteralPath local-output/siblings-wide-tracks -Force | Select-Object Name`
> - Ran `@'
> from pathlib import Path
> from openpyxl import load_workbook
> from visual_phaser.project import read_metadata,validate_xlsx
> path=Path('local-output/siblings-ordered-tracks/local_siblings_reference.xlsx')
> p=read_metadata(path); validate_xlsx(path); w=load_workbook(path,read_only=True)
> expected=['Diane - Tom','Diane - Ray','Tom - Ray']
> for chrom,d in p['chromosomes'].items():
>     assert [w['Chr'+chrom].cell(t['row'],7).value for t in d['tracks'].values()]==expected
>     assert len(d['boundaries'])-2==len(d['candidates'])
> w.close(); print('Verified requested pair order on all 22 chromosome sheets; resolution',p['display_resolution'])
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

Corrected on all 22 chromosome sheets:

1. Diane - Tom
2. Diane - Ray
3. Tom - Ray

[Open the updated workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-ordered-tracks/local_siblings_reference.xlsx)

The wider tracks and top scales are retained.

> numbers in row 2 should be left-justified

<details><summary>4 previous messages</summary>

> I’ll make the row 2 numbers left-aligned in the renderer and the current workbook.
>
> <details><summary>Edited a file, ran 3 commands</summary>
>
> - Ran `rg -n 'cell\(2|Cells\(2' visual_phaser/workbook.py; Get-ChildItem -LiteralPath local-output -Filter '*.xlsx' -Recurse | Select-Object FullName`
> - Wrote `./visual_phaser/workbook.py` (+3 -2)
> - Ran `@'
> from copy import deepcopy
> from pathlib import Path
> import zipfile
> import xml.etree.ElementTree as ET
> from openpyxl import load_workbook
> from visual_phaser.project import output_transaction,validate_xlsx
> path=Path('local-output/siblings-ordered-tracks/local_siblings_reference.xlsx')
> ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
> tag=lambda name:'{'+ns['s']+'}'+name
> with zipfile.ZipFile(path) as archive:
>     parts={item.filename:archive.read(item.filename) for item in archive.infolist()}
> styles=ET.fromstring(parts['xl/styles.xml']); formats=styles.find('s:cellXfs',ns); mapped={}
> workbook=ET.fromstring(parts['xl/workbook.xml'])
> relationships=ET.fromstring(parts['xl/_rels/workbook.xml.rels'])
> rels={r.get('Id'):r.get('Target') for r in relationships}
> count=0
> for sheet in workbook.find('s:sheets',ns):
>     if not sheet.get('name','').startswith('Chr'):
>         continue
>     target=rels[sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
>     part=target.lstrip('/') if target.startswith('/') else 'xl/'+target
>     root=ET.fromstring(parts[part])
>     for cell in root.findall("s:sheetData/s:row[@r='2']/s:c",ns):
>         if cell.get('t','n')!='n' or cell.find('s:v',ns) is None:
>             continue
>         old=int(cell.get('s','0'))
>         if old not in mapped:
>             fmt=deepcopy(formats[old]); align=fmt.find('s:alignment',ns)
>             if align is None:
>                 align=ET.SubElement(fmt,tag('alignment'))
>             align.set('horizontal','left'); fmt.set('applyAlignment','1')
>             mapped[old]=len(formats); formats.append(fmt)
>         cell.set('s',str(mapped[old])); count+=1
>     parts[part]=ET.tostring(root,encoding='utf-8',xml_declaration=True)
> assert count>0
> formats.set('count',str(len(formats))); parts['xl/styles.xml']=ET.tostring(styles,encoding='utf-8',xml_declaration=True)
> with output_transaction(path.parent) as stage:
>     staged=stage/path.name
>     with zipfile.ZipFile(staged,'w',compression=zipfile.ZIP_DEFLATED) as archive:
>         for name,data in parts.items():
>             archive.writestr(name,data)
>     validate_xlsx(staged)
>     wb=load_workbook(staged,read_only=True)
>     try:
>         for ws in wb:
>             if ws.title.startswith('Chr'):
>                 assert all(c.alignment.horizontal=='left' for row in ws.iter_rows(min_row=2,max_row=2) for c in row if isinstance(c.value,(int,float)))
>     finally:
>         wb.close()
> print('Left-aligned',count,'row 2 numbers across all chromosome sheets. Backup created.')
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> Windows blocked replacing the current workbook. I’ll save a new copy with the alignment change; future workbooks will also use left-aligned row 2 numbers.
>
> <details><summary>Ran a command</summary>
>
> - Ran `@'
> from copy import deepcopy
> from pathlib import Path
> import zipfile
> import xml.etree.ElementTree as ET
> from openpyxl import load_workbook
> from visual_phaser.project import output_transaction,validate_xlsx
> folder=Path('local-output/siblings-ordered-tracks'); source=folder/'local_siblings_reference.xlsx'; target=folder/'local_siblings_reference_left_aligned.xlsx'
> ns={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}; tag=lambda n:'{'+ns['s']+'}'+n
> with zipfile.ZipFile(source) as z:
>     parts={i.filename:z.read(i.filename) for i in z.infolist()}
> styles=ET.fromstring(parts['xl/styles.xml']); formats=styles.find('s:cellXfs',ns); mapped={}; count=0
> rels={r.get('Id'):r.get('Target') for r in ET.fromstring(parts['xl/_rels/workbook.xml.rels'])}
> for sheet in ET.fromstring(parts['xl/workbook.xml']).find('s:sheets',ns):
>     if not sheet.get('name','').startswith('Chr'): continue
>     name=rels[sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')]
>     name=name.lstrip('/') if name.startswith('/') else 'xl/'+name
>     root=ET.fromstring(parts[name])
>     for c in root.findall("s:sheetData/s:row[@r='2']/s:c",ns):
>         if c.get('t','n')!='n' or c.find('s:v',ns) is None: continue
>         old=int(c.get('s','0'))
>         if old not in mapped:
>             fmt=deepcopy(formats[old]); align=fmt.find('s:alignment',ns)
>             if align is None: align=ET.SubElement(fmt,tag('alignment'))
>             align.set('horizontal','left'); fmt.set('applyAlignment','1'); mapped[old]=len(formats); formats.append(fmt)
>         c.set('s',str(mapped[old])); count+=1
>     parts[name]=ET.tostring(root,encoding='utf-8',xml_declaration=True)
> formats.set('count',str(len(formats))); parts['xl/styles.xml']=ET.tostring(styles,encoding='utf-8',xml_declaration=True)
> with output_transaction(folder) as stage:
>     out=stage/target.name
>     with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
>         for name,data in parts.items(): z.writestr(name,data)
>     validate_xlsx(out); wb=load_workbook(out,read_only=True)
>     try:
>         for ws in wb:
>             if ws.title.startswith('Chr'):
>                 assert all(c.alignment.horizontal=='left' for row in ws.iter_rows(min_row=2,max_row=2) for c in row if isinstance(c.value,(int,float)))
>     finally: wb.close()
> print('Verified left alignment of',count,'row 2 numbers in',target)
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

Row 2 numbers are now left-aligned on all chromosome sheets, and the renderer is updated for future workbooks.

[Open the updated copy](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-ordered-tracks/local_siblings_reference_left_aligned.xlsx)

> what improvements over the original pull have been implemented?

<details><summary>2 previous messages</summary>

> I’ll check the implementation record against the current code, including which features are verified and which still need Excel testing.
>
> <details><summary>Ran a command</summary>
>
> - Ran `Get-Content CHANGELOG.md; Get-Content docs/IMPLEMENTATION_STATUS.md | Select-Object -Last 85; Get-Content README.md | Select-Object -First 42; git branch --show-current`
>
> </details>
</details>

The current `new_dev_rjs` fork retains the **original genetics and automatic RP assignment by default**, with these additions:

| Area | Implemented improvement |
|---|---|
| Input handling | Explicit kit-to-file mapping, duplicate-marker checks, compatible alias deduplication, build checks and explicit VCF sample selection. |
| RP review | Inspectable BP boundaries, contributing pairs, kit votes and tied assignments. Kit names containing hyphens work correctly. |
| Graphics | Shared genomic coordinates for columns, comparison graphics and scale. Wider tracks controlled by resolution, continuous two-band comparison images and restored Mb rulers. |
| Workbook safety | Staged output, backups and rollback; protection against accidental regeneration; no deletion of unrelated PNG files. |
| Cousin imports | Repeated imports are detected; changed comparisons require explicit replacement. Separate import reports preserve earlier sibling exports. |
| Audit information | Raw classifications, repair logs, input hashes, parameters, comparison statuses and project metadata. |
| Windows access | Generated files inherit destination-folder permissions, preventing the access-denied problem. |
| Maintenance | Separate, testable modules, dependency files, regression fixtures and CI configuration. |

An **optional `GENETICS_PRESET = 'improved'`** adds corrected diploid matching, stricter missing-call handling, symmetric repair and revised segment endpoints. It is **not the current default**.

Some recent changes—restoring the original RP behavior, continuous graphics and scale—corrected regressions I introduced; those should not be counted as improvements over upstream.

Verification currently stands at **79 tests passed, 1 skipped**. COM realignment and manual boundary mapping are implemented, but actual Excel integration remains unverified. The packaged `.exe` has not been rebuilt.

The detailed record is in [IMPLEMENTATION_STATUS.md](/C:/Users/rjs/Documents/GitHub/visual-phaser/docs/IMPLEMENTATION_STATUS.md).

> explain :
> "offline" explicitly creates
> # an UNVERIFIED layout for inspection; existing projects always use COM.

That comment describes two workbook-writing methods:

- **`offline`** creates an `.xlsx` without running Excel. It estimates column widths and image positions. **UNVERIFIED refers to their appearance and alignment in Excel—not the DNA calculations.** Your recent workbooks use this method.
- **`com`** controls installed desktop Excel, allowing the program to measure actual column positions and redraw graphics accordingly.

“Existing projects always use COM” refers to the implemented **cousin-append and realignment commands**. It isn’t an absolute restriction on editing an existing file: we also made your row-2 formatting change directly in the workbook XML.

The comment should be clearer:

```python
# "offline" creates a new workbook without Excel; layout is estimated.
# Cousin append and realignment currently require Excel COM.
```

> this PC is using LibreOffice - does it work the same

<details><summary>2 previous messages</summary>

> I’ll check LibreOffice’s documentation to distinguish opening the workbook from running the automation commands.
>
> <details><summary>Searched the web</summary>
>
> Searched the web for `site.help.libreoffice.org Microsoft Office files open save xlsx Calc ...`
>
> </details>
</details>

**LibreOffice can open and edit these workbooks, but the automation does not work the same.** Calc supports `.xlsx` files, though formatting can differ from Excel. [LibreOffice documentation](https://help.libreoffice.org/latest/en-US/text/shared/guide/ms_user.html)

For this fork:

| Function | LibreOffice |
|---|---|
| Generate a workbook using `offline` | Works without Excel |
| Open, inspect and manually edit it | Supported by Calc; exact layout needs checking |
| Run the current COM realignment | **No—it specifically controls Microsoft Excel** |
| Run the current cousin-append command | **No—it currently requires Excel COM** |

That explains the earlier “Invalid class string” error. I built those automation paths around Excel; they need a LibreOffice-specific backend for your PC.

For now, use `WORKBOOK_BACKEND = 'offline'`. Here, **UNVERIFIED** means we haven’t checked the generated layout through Calc itself; it does not mean the DNA calculations failed.

> can we get rid of the COM requirement

<details><summary>10 previous messages</summary>

> I’ll remove the Excel COM requirement from cousin imports and realignment, and make offline workbook updates preserve the existing workbook’s manual cells and graphics.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Get-Content visual_phaser/runner.py | Select-Object -Skip 114 -First 58; Get-Content visual_phaser/runner.py | Select-Object -Skip 268 -First 42; Get-Content visual_phaser/workbook.py | Select-Object -Skip 213 -First 80; Get-Content visual_phaser/workbook.py | Select-Object -Skip 371 -First 66; Get-Content tests/test_fork_workbook.py | Select-Object -Skip 225 -First 90; rg -n 'com|offline|WORKBOOK_BACKEND' VP_configV1.py tests/test_fork_adapters.py`
> - Ran `Get-Content visual_phaser/runner.py | Select-Object -Skip 257 -First 20; Get-Content tests/test_fork_adapters.py | Select-Object -Skip 69 -First 18; Get-Content visual_phaser/workbook.py | Select-Object -Skip 347 -First 30; Get-Content tests/test_boundary_mapping.py | Select-Object -First 20`
>
> </details>
>
> The COM dependency is confined to workbook updates; the DNA calculations already run without Excel. I’ll add an offline update path that changes only the fork’s data and graphics inside the `.xlsx`, while retaining manual cells, styles, comments, and other package parts.
>
> This will make append and realignment independent of an installed office application. Their layout will still use estimated spreadsheet dimensions.
>
> <details><summary>Created 2 files, edited 8 files, ran 2 commands</summary>
>
> - Wrote `./visual_phaser/offline.py` (+363 -0)
> - Wrote `./AGENTS.md` (+4 -2)
> - Wrote `./visual_phaser/offline.py` (+1 -2)
> - Wrote `./visual_phaser/runner.py` (+7 -5)
> - Ran `@'
> from pathlib import Path
> p=Path('VP_configV1.py')
> s=p.read_text(encoding='utf-8')
> a=s.index('# New projects require local Excel COM by default.')
> b=s.index('TRACK_WIDTH_PT',a)
> s=s[:a]+'''# Offline creation, cousin append and realignment work without Excel/COM.
> # Layout uses estimated column dimensions; "com" optionally measures Excel.
> WORKBOOK_BACKEND = 'offline'
> '''+s[b:]
> p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
> '@ | .\.venv\Scripts\python.exe -`
> - Wrote `./VP_Config_GUI.py` (+1 -1)
> - Wrote `./requirements-excel.txt` (+3 -0)
> - Wrote `./requirements.txt` (+0 -1)
> - Wrote `./tests/test_fork_adapters.py` (+1 -0)
> - Wrote `./tests/test_fork_workbook.py` (+1 -0)
> - Wrote `./tools/run_local_siblings.py` (+1 -1)
> - Ran `Test-Path -LiteralPath 'C:\Program Files\LibreOffice\program\soffice.exe'
> Get-ChildItem -LiteralPath local-output -Filter '*.xlsx' -Recurse | Select-Object FullName`
>
> </details>
>
> The offline backend is wired into both append and realignment, and `offline` is now the default. I’m checking that updates preserve formulas, comments, formatting and user drawings, and that repeating a cousin import doesn’t duplicate tracks.
>
> LibreOffice is installed here, so I’ll also test a workbook round trip through Calc.
>
> <details><summary>Created 2 files, edited 3 files, ran 6 commands</summary>
>
> - Wrote `./tests/test_offline_updates.py` (+139 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_offline_updates.py`
> - Wrote `./visual_phaser/offline.py` (+18 -2)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_offline_updates.py`
> - Ran `& 'C:\Program Files\LibreOffice\program\soffice.com' --version
> Get-Content pytest.ini
> Get-Content docs/MIGRATION.md | Select-Object -First 45`
> - Wrote `./pytest.ini` (+1 -0)
> - Wrote `./tests/test_libreoffice_integration.py` (+46 -0)
> - Ran `$env:VP_TEST_LIBREOFFICE='1'
> .\.venv\Scripts\python.exe -m pytest -q -s tests/test_libreoffice_integration.py`
> - Ran `rg -n 'require.*COM|always require|always use COM|COM.*requir|only.*COM|Excel.*required|default.*COM|existing.*COM' README.md docs/MIGRATION.md docs/TROUBLESHOOTING.md docs/EXCEL_VERIFICATION.md VP_configV1.py tools visual_phaser requirements*; Get-Content docs/TROUBLESHOOTING.md | Select-Object -First 70; Get-Content README.md | Select-Object -Skip 37 -First 35`
> - Wrote `./tests/test_libreoffice_integration.py` (+6 -1)
> - Ran `$env:VP_TEST_LIBREOFFICE='1'
> .\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> The first real LibreOffice check passed: Calc saved a synthetic workbook, and the fork then appended cousin tracks and realigned it without COM. Formulas, comments, formatting, merged cells and the user drawing survived.
>
> I’m now running the full suite, including reopening the updated workbook through Calc, and updating the configuration comments and documentation.
>
> <details><summary>Edited 5 files, ran 3 commands</summary>
>
> - Wrote `./README.md` (+16 -8)
> - Wrote `./docs/MIGRATION.md` (+13 -9)
> - Wrote `./docs/TROUBLESHOOTING.md` (+5 -5)
> - Ran `@'
> from pathlib import Path
> p=Path('VP_configV1.py')
> s=p.read_text(encoding='utf-8').replace('TRACK_WIDTH_PT and measured Excel COM geometry. Offline layouts are unverified.', 'TRACK_WIDTH_PT and saved column geometry. Offline layouts use estimated dimensions;\nExcel COM measurement is optional.')
> p.write_bytes(s.replace('\n','\r\n').encode('utf-8'))
> '@ | .\.venv\Scripts\python.exe -`
> - Wrote `./tests/test_offline_updates.py` (+4 -1)
> - Wrote `./visual_phaser/offline.py` (+9 -0)
> - Ran `$env:VP_TEST_LIBREOFFICE='1'
> .\.venv\Scripts\python.exe -m pytest -q`
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
> .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py
> rg -n 'always require COM|always use COM|only.*COM|require local Excel|COM by default' README.md VP_configV1.py docs/MIGRATION.md docs/TROUBLESHOOTING.md AGENTS.md
> Get-Content docs/EXCEL_VERIFICATION.md | Select-Object -First 17`
>
> </details>
>
> The full check passed: **85 tests passed**, including a LibreOffice 26.2.2.2 round trip before and after offline append/realignment. The only skipped test requires Microsoft Excel.
>
> COM is now optional, and pywin32 is no longer required for the default workflow. Keep the workbook closed while the program updates it; the updates still create backups.
>
> <details><summary>Created a file, edited 2 files, ran a command</summary>
>
> - Wrote `./CHANGELOG.md` (+6 -0)
> - Wrote `./docs/EXCEL_VERIFICATION.md` (+4 -2)
> - Wrote `./docs/LIBREOFFICE_VERIFICATION.md` (+35 -0)
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s+='''\n## COM requirement removed\n\nThe user's later instruction supersedes all earlier COM-only update requirements.\nOffline is now the default for creation, cousin append and realignment. The new\noffline.py backend edits owned spreadsheet XML and graphics without resaving an\nexisting workbook through openpyxl. Unrelated package parts remain intact.\nIt reads reviewed BP mappings and candidate notes, preserves saved column widths\non append, rebuilds estimated geometry on realignment, and allocates cousin rows\nafter manual cell and drawing content. It retains manual formulas, comments,\nstyles, merges and drawings and supports transactional backups/rollback. Repeated\nimports remain idempotent. Excel COM remains an explicitly selected optional backend;\npywin32 moved to requirements-excel.txt. Root configuration now defaults to offline.\n\nActual LibreOffice 26.2.2.2, build 1f77d10d6938fd34972958f64b2bcfa54f8b1ba5,\nwas exercised through an isolated headless profile with synthetic data only. Calc\nsaved a fixture, the fork appended cousin tracks and realigned offline, then Calc\nopened/saved the updated result. Manual content, comments, formatting, merges,\nimages and metadata checks passed. A separate test preserves opaque package parts\nand unselected chromosome XML byte-for-byte, and checks rollback on render failure.\nWith VP_TEST_LIBREOFFICE=1 the full suite passed: 85 passed, 1 skipped (30.15 s).\nThe skip is the optional actual-Excel test. Offline layout still uses estimated\ndimensions; this is not precise Calc point-geometry certification. Details are in\nLIBREOFFICE_VERIFICATION.md. No private workbook was modified for this verification.\n'''
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

Done. `WORKBOOK_BACKEND = 'offline'` is now the default and supports:

- Workbook creation
- Cousin imports
- Realignment

Excel and COM are no longer required. Updates preserve manual work and create backups. Close the workbook in Calc before updating it.

Verified with **LibreOffice 26.2.2.2**: **85 tests passed**, one optional Excel test skipped. Layout dimensions remain estimated.

> what does
> WORKBOOK_BACKEND = 'offline'
> mean in vp_configv1?

`WORKBOOK_BACKEND = 'offline'` means **Python creates and updates the `.xlsx` file directly**, without controlling Excel or LibreOffice.

It supports workbook creation, cousin imports and realignment. You then open the result in LibreOffice Calc.

“Offline” refers to the workbook-writing method—not your internet connection. Column widths and image positions are calculated rather than measured inside Calc. Close the workbook before running an update.

> without COM what is the point

It selects how the program writes the workbook:

- **`'offline'`** writes the file directly and works with your LibreOffice setup.
- **`'com'`** optionally controls Microsoft Excel.

For your PC, the setting adds no useful choice—you’ll always use `'offline'`. It remains only to support the optional Excel method. We could remove the setting and make direct file writing the standard behavior.

> since python can inspect screen width and resolution, why is anything else needed to compute the equivalent of ?

Screen width can help choose **how wide to display a chromosome**, but it doesn’t determine spreadsheet column widths.

The mismatch is between units:

- Images have pixel dimensions.
- Spreadsheet columns use units based on the workbook’s font.
- Zoom and Windows display scaling affect their on-screen appearance.

The same workbook can also open on another monitor, so its alignment shouldn’t depend on the monitor used to generate it.

**You shouldn’t need to calibrate `SCALE_FACTOR` manually.** Python can calculate the conversion from the desired track width and workbook font metrics. Screen width could optionally choose a convenient initial viewing size.

In this fork, `SCALE_FACTOR` is already ignored. `TRACK_WIDTH_PT` and `RESOLUTION` determine the requested width; the remaining approximation is converting that width into spreadsheet column units.

> columns B through G have changed from the original code: different width spec and no outlines anymore

<details><summary>4 previous messages</summary>

> I’ll compare columns B–G with the original code and restore their widths and outlines.
>
> <details><summary>Ran a command</summary>
>
> - Ran `rg -n 'column_dimensions|Border\(|border|width =' Visual_Phaser.V1.3.2.py visual_phaser/workbook.py; git show 9e00b0a05b3aef4c238ba7d679af901d4fb94713:Visual_Phaser.V1.3.2.py | Select-String -Pattern 'column_dimensions|Border\(|border|width =' -Context 3,5; Get-ChildItem -LiteralPath local-output -Filter '*.xlsx' -Recurse | Select-Object FullName`
>
> </details>
>
> The original widths for B–G were `5, 11, 12, 11, 13, 14`. It also centered the segment-table headers and values and gave them thin borders. I replaced those widths and omitted the table borders; I’ll restore them while keeping the wider chromosome tracks.
>
> <details><summary>Edited 2 files, ran 3 commands</summary>
>
> - Wrote `./visual_phaser/workbook.py` (+12 -3)
> - Wrote `./tests/test_fork_workbook.py` (+22 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `@'
> from copy import deepcopy
> from pathlib import Path
> import zipfile
> import xml.etree.ElementTree as ET
> from openpyxl import load_workbook
> from visual_phaser.project import output_transaction,validate_xlsx,read_metadata
> from visual_phaser.offline import NS,q,serialize,sheet_map
> from visual_phaser.workbook import TABLE_BORDER,TABLE_COLUMN_WIDTHS
> folder=Path('local-output/siblings-ordered-tracks')
> source=folder/'local_siblings_reference_left_aligned.xlsx'
> if not source.exists(): source=folder/'local_siblings_reference.xlsx'
> target=folder/'local_siblings_reference_restored_tables.xlsx'
> project=read_metadata(source)
> with zipfile.ZipFile(source) as z: parts={i.filename:z.read(i.filename) for i in z.infolist()}
> sheets=sheet_map(parts); wb=load_workbook(source,read_only=True)
> styles=ET.fromstring(parts['xl/styles.xml']); borders=styles.find(q('borders')); formats=styles.find(q('cellXfs'))
> border=TABLE_BORDER.to_tree()
> for node in border.iter():
>     if '}' not in node.tag: node.tag=q(node.tag)
> borderid=len(borders); borders.append(border); borders.set('count',str(len(borders)))
> stylemap={}; checked=0
> for chrom,data in project['chromosomes'].items():
>     ws=wb['Chr'+chrom]; selected=set(); in_table=False
>     for i,row in enumerate(ws.iter_rows(min_row=3,min_col=2,max_col=6,values_only=True),3):
>         if row[0]=='Chr' and row[1] in ('Start bp','Start Mb'):
>             in_table=True; selected.update(str(c)+':'+str(i) for c in range(2,7))
>         elif in_table and isinstance(row[0],(int,float)):
>             selected.update(str(c)+':'+str(i) for c in range(2,7))
>         else: in_table=False
>     part=sheets['Chr'+chrom]; root=ET.fromstring(parts[part]); cols=root.find(q('cols'))
>     for col in list(cols):
>         lo,hi=int(col.get('min')),int(col.get('max'))
>         if hi<2 or lo>7: continue
>         cols.remove(col)
>         if lo<2:
>             left=deepcopy(col); left.set('max','1'); cols.append(left)
>         if hi>7:
>             right=deepcopy(col); right.set('min','8'); cols.append(right)
>     widths=list(TABLE_COLUMN_WIDTHS)
>     for track in data['tracks'].values():
>         label=' - '.join(project.get('kit_labels',{}).get(k,k) for k in track['pair'])
>         if len(label)>widths[-1]: widths[-1]=len(label)+2
>     for i,width in enumerate(widths,2):
>         cols.append(ET.Element(q('col'),min=str(i),max=str(i),width=str(width),customWidth='1'))
>     cols[:]=sorted(cols,key=lambda n:int(n.get('min')))
>     for row in root.findall('s:sheetData/s:row',NS):
>         for cell in row.findall('s:c',NS):
>             from openpyxl.utils.cell import coordinate_from_string,column_index_from_string
>             col,r=coordinate_from_string(cell.get('r'))
>             if str(column_index_from_string(col))+':'+str(r) not in selected: continue
>             old=int(cell.get('s','0'))
>             if old not in stylemap:
>                 fmt=deepcopy(formats[old]); fmt.set('borderId',str(borderid)); fmt.set('applyBorder','1'); fmt.set('applyAlignment','1')
>                 align=fmt.find(q('alignment'))
>                 if align is None: align=ET.SubElement(fmt,q('alignment'))
>                 align.set('horizontal','center'); stylemap[old]=len(formats); formats.append(fmt)
>             cell.set('s',str(stylemap[old])); checked+=1
>     parts[part]=serialize(root,parts[part])
> wb.close(); formats.set('count',str(len(formats))); parts['xl/styles.xml']=serialize(styles,parts['xl/styles.xml'])
> with output_transaction(folder) as stage:
>     out=stage/target.name
>     with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
>         for part,value in parts.items(): z.writestr(part,value)
>     validate_xlsx(out)
>     verify=load_workbook(out)
>     try:
>         for chrom in project['chromosomes']:
>             ws=verify['Chr'+chrom]
>             assert [ws.column_dimensions[c].width for c in 'BCDEFG']==list(TABLE_COLUMN_WIDTHS)
>             for row in ws.iter_rows(min_row=3,min_col=2,max_col=6):
>                 if row[1].value is not None:
>                     assert all(c.border.left.style=='thin' and c.border.right.style=='thin' and c.border.top.style=='thin' and c.border.bottom.style=='thin' for c in row)
>             assert all(c.alignment.horizontal=='left' for c in ws[2] if isinstance(c.value,(int,float)))
>     finally: verify.close()
> print('Restored original B:G widths and',checked,'outlined table cells across 22 chromosomes:',target)
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `@'
> from copy import deepcopy
> from pathlib import Path
> import zipfile
> import xml.etree.ElementTree as ET
> from openpyxl import load_workbook
> from openpyxl.utils.cell import coordinate_from_string,column_index_from_string
> from visual_phaser.project import output_transaction,validate_xlsx
> from visual_phaser.offline import NS,q,serialize,sheet_map
> from visual_phaser.workbook import TABLE_COLUMN_WIDTHS
> folder=Path('local-output/siblings-ordered-tracks'); source=folder/'local_siblings_reference_left_aligned.xlsx'; target=folder/'local_siblings_reference_restored_tables.xlsx'
> with zipfile.ZipFile(source) as z: parts={i.filename:z.read(i.filename) for i in z.infolist()}
> sheets=sheet_map(parts); wb=load_workbook(source,read_only=True)
> styles=ET.fromstring(parts['xl/styles.xml']); borders=styles.find(q('borders')); formats=styles.find(q('cellXfs'))
> borderid=len(borders); border=ET.SubElement(borders,q('border'))
> for side in ('left','right','top','bottom'): ET.SubElement(border,q(side),style='thin')
> borders.set('count',str(len(borders))); mapped={}; checked=0; touched={}
> for title,part in sheets.items():
>     if not title.startswith('Chr'): continue
>     selected=set(); in_table=False
>     for i,row in enumerate(wb[title].iter_rows(min_row=3,min_col=2,max_col=6,values_only=True),3):
>         header=row[0]=='Chr' and row[1] in ('Start bp','Start Mb')
>         if header or (in_table and isinstance(row[0],(int,float))):
>             in_table=True; selected.update((c,i) for c in range(2,7))
>         else: in_table=False
>     root=ET.fromstring(parts[part]); cols=root.find(q('cols'))
>     for col in list(cols):
>         lo,hi=int(col.get('min')),int(col.get('max'))
>         if hi<2 or lo>7: continue
>         cols.remove(col)
>         if lo<2:
>             left=deepcopy(col); left.set('max','1'); cols.append(left)
>         if hi>7:
>             right=deepcopy(col); right.set('min','8'); cols.append(right)
>     for i,width in enumerate(TABLE_COLUMN_WIDTHS,2): cols.append(ET.Element(q('col'),min=str(i),max=str(i),width=str(width),customWidth='1'))
>     cols[:]=sorted(cols,key=lambda n:int(n.get('min')))
>     for cell in root.findall('s:sheetData/s:row/s:c',NS):
>         col,row=coordinate_from_string(cell.get('r'))
>         if (column_index_from_string(col),row) not in selected: continue
>         old=int(cell.get('s','0'))
>         if old not in mapped:
>             fmt=deepcopy(formats[old]); fmt.set('borderId',str(borderid)); fmt.set('applyBorder','1'); fmt.set('applyAlignment','1')
>             align=fmt.find(q('alignment'))
>             if align is None: align=ET.SubElement(fmt,q('alignment'))
>             align.set('horizontal','center'); mapped[old]=len(formats); formats.append(fmt)
>         cell.set('s',str(mapped[old])); checked+=1
>     parts[part]=serialize(root,parts[part]); touched[title]=selected
> wb.close(); formats.set('count',str(len(formats))); parts['xl/styles.xml']=serialize(styles,parts['xl/styles.xml'])
> with output_transaction(folder) as stage:
>     out=stage/target.name
>     with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
>         for name,value in parts.items(): z.writestr(name,value)
>     validate_xlsx(out); verify=load_workbook(out)
>     try:
>         for title,cells in touched.items():
>             ws=verify[title]
>             assert [ws.column_dimensions[c].width for c in 'BCDEFG']==list(TABLE_COLUMN_WIDTHS)
>             for col,row in cells:
>                 cell=ws.cell(row,col)
>                 assert cell.alignment.horizontal=='center'
>                 assert all(getattr(cell.border,s).style=='thin' for s in ('left','right','top','bottom'))
>             assert all(c.alignment.horizontal=='left' for c in ws[2] if isinstance(c.value,(int,float)))
>     finally: verify.close()
> print('Restored original B:G widths and',checked,'outlined table cells on',len(touched),'sheets:',target)
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

Restored the original **B–G widths** and **B–F table borders and centered values**.

[Open the corrected workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/siblings-ordered-tracks/local_siblings_reference_restored_tables.xlsx)

Verified all 22 sheets. Wider chromosome tracks and left-aligned row 2 numbers are retained. Future workbooks use the restored formatting.

> are the points in Visual_Phaser_Fork_Implementation implemented?

<details><summary>4 previous messages</summary>

> I’ll audit the implementation document against the current code and tests, including where your later instructions changed the original requirements.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Get-Content docs/Visual_Phaser_Fork_Implementation.md; Get-Content docs/IMPLEMENTATION_STATUS.md | Select-Object -First 130; git status --short`
> - Ran `rg -n 'GENETICS_PRESET|WORKBOOK_BACKEND|SCALE_FACTOR|RESOLUTION|TRACK_WIDTH' VP_configV1.py; rg -n '^def |build|marker|palindrom|strand' visual_phaser/ingestion.py | Select-Object -Last 26; rg -n '^def test_' tests/test_fork_genetics.py tests/test_boundary_mapping.py tests/test_offline_updates.py tests/test_libreoffice_integration.py; Get-Content .github/workflows/tests.yml; rg -n 'visual_phaser|dplot_final|fracts|SCALE_FACTOR' 'parental relationship/Parental_Relationship_V4.py'; Get-Content visual_phaser/recombination.py | Select-Object -First 30`
>
> </details>
>
> The implementation is substantial, but it does not meet every point in the document. Some requirements remain unverified; others changed at your request—especially COM, the original RP selection and kit assignment, and continuous graphics.
>
> The corrected genetics are available as an opt-in preset, while the current default uses the original genetics. I also confirmed that the separate `Parental_Relationship_V4.py` script has not been migrated to the new renderer.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `$env:VP_TEST_LIBREOFFICE='1'
> .\.venv\Scripts\python.exe -m pytest -q`
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> marker='## Stage A'
> offset=s.index(marker)
> overview='''## Current requirements audit
>
> This overview supersedes the earlier stage notes where later user instructions
> changed the design. The original implementation document remains unchanged.
> The complete original definition of done has **not** been achieved.
>
> | Requirement group | Current disposition |
> |---|---|
> | A: baseline and reproducibility | Implemented: pinned upstream source, original tests, synthetic fixtures, genetic golden, structural workbook snapshot and hashes. This is regression evidence, not independent biological validation. |
> | B: safety and ingestion | Implemented for tested modes: explicit kit/file identity, normalization, duplicate/conflict handling, per-pair statuses, build checks, GT-based VCF, scoped temporary files, backups and rollback. Manual content preservation tested in synthetic OOXML and actual Calc round trips. Broader input/assembly and all-office-feature certification remain incomplete. |
> | C: coordinates and layout | Shared physical axes, metadata, explicit BP mapping, realignment and inactive SCALE_FACTOR implemented. Default offline dimensions are estimated using a character-to-point conversion; the document's actual measured <=0.75-point Excel geometry gate is NOT satisfied. COM is optional by later user instruction. Continuous images replace per-column tiles by later user instruction and need realignment after individual column width changes. |
> | D: genetic corrections | Corrected IBS/missing calls, repair, endpoints, map precision/coverage and gap diagnostics implemented in the improved preset. Current default is legacy, per user instruction; therefore these changes are not all active in default runs. Broader independent map/build provenance and scientific truth validation remain open. |
> | E: RP and cousin workflow | Candidate/audit tables, review notes, explicit boundary split/merge mapping, distinct pair IDs, cousin imports, duplicate-import prevention and exports implemented. Original binned RP selection, tolerance suppression and deterministic tied-kit choice were restored per user instruction. Consequently the original document's resolution-independent and never-suppress-close-events RP requirements are not implemented in the active selection path. |
> | F: validation and delivery | Local Python 3.12, regression/OOXML tests and actual LibreOffice 26.2.2.2 integration verified. CI matrix configured but not run here. Excel 2010/2024, DPI/font/zoom matrix, broader peak-memory/capacity and independent inheritance truth checks remain incomplete. Existing packaged executables have not been rebuilt. |
>
> Other limits: native cell-color rendering has not been prototyped; review text
> alone does not automatically reject an RP/remove its column (explicit boundary
> mapping is required). The separate parental relationship/Parental_Relationship_V4.py
> script still uses its original plotting implementation; it is not routed through
> the new visual_phaser modules. X/PAR/ploidy limits remain documented.
>
> Historical audit IDs below describe implemented corrections and original checks;
> where genetic IDs refer to genetics.py they apply to the improved preset, not
> necessarily to the default legacy preset. Earlier COM-only statements are
> superseded by the offline update section and the user's later instructions.
>
> '''
> s=s[:offset]+overview+s[offset:]
> s=s.replace('## Stage results and gate status', '## Earlier stage results and gate status')
> s=s.replace('- Latest full suite including missing-versus-called alias handling and stable', '- Earlier full suite including missing-versus-called alias handling and stable')
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
> - Ran ``@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> needle='The complete original definition of done has **not** been achieved.\n'
> s=s.replace(needle,needle+'\nAudit verification: `VP_TEST_LIBREOFFICE=1` with `.venv/Scripts/python -m pytest -q`\nreturned **86 passed, 1 skipped** (34.95 s). The skip is actual Excel integration.\n',1)
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -``
>
> </details>
</details>

**Not completely.** Much is implemented, but the document’s full definition of done has not been met.

| Stage | Current status |
|---|---|
| **A — Baseline** | Implemented: pinned upstream version, fixtures, regression comparisons and workbook snapshots. |
| **B — Safety/imports** | Implemented for tested inputs: validation, duplicate handling, backups, rollback and preservation of manual content. |
| **C — Coordinates/layout** | Shared coordinates, metadata and realignment implemented. Offline geometry remains estimated; the specified measured alignment tolerance is unverified. |
| **D — Genetic corrections** | Implemented in the **`improved` preset**. Your current default is **`legacy`**, so those corrections are not all active. |
| **E — RPs/cousins** | Imports, review tables and boundary mapping implemented. Original RP selection and kit assignment were restored at your request, differing from the document’s proposed RP algorithm. |
| **F — Validation/release** | Partially complete. Current run: **86 passed, 1 skipped**, including actual LibreOffice integration. |

Outstanding items include Excel certification, the Python-version matrix, broader independent genetic/map validation, and rebuilding the packaged executables. COM-first operation and per-column graphics were superseded by your later requests.

**The separate `Parental_Relationship_V4.py` script currently open in your editor has not been migrated.** These changes apply to the main Visual Phaser entry point and `visual_phaser` package.

I updated [IMPLEMENTATION_STATUS.md](/C:/Users/rjs/Documents/GitHub/visual-phaser/docs/IMPLEMENTATION_STATUS.md) with the current audit and remaining gaps.

> "the document’s proposed RP algorithm" failed badly at determining the correct placement and number of RPs
>
> I have not yet seen an "improved" run

<details><summary>10 previous messages</summary>

> You’re right. My implementation of the proposed RP method produced excessive boundaries, and it wasn’t validated as a replacement for the original.
>
> I’ll generate an `improved` genetics run using your files, keeping the restored RP selector, comparison order and workbook formatting. That will let you compare the genetic changes separately from the failed RP method.
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `Get-Content tools/run_local_siblings.py | Select-Object -First 82; Get-Content VP_configV1.py | Select-Object -Skip 151 -First 22; Get-ChildItem -LiteralPath 'C:\temp\Visual-phaser' -Filter '*raw_dna*.txt' | Select-Object Name; Get-ChildItem -LiteralPath local-output -Directory | Select-Object Name`
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output\preset-comparison\improved --build GRCh37 --backend offline --genetics-preset improved --siblings Diane Tom Ray`
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output\preset-comparison\legacy --build GRCh37 --backend offline --genetics-preset legacy --siblings Diane Tom Ray`
> - Ran `Get-Content visual_phaser/genetics.py | Select-Object -First 74; Get-Content visual_phaser/runner.py | Select-Object -Skip 64 -First 62; Get-Content .gitignore | Select-Object -Last 8`
>
> </details>
>
> Both runs are progressing through the same 22-autosome dataset. I’m also generating a matched legacy run with the same settings, so the comparison isolates the genetics preset.
>
> Both use the restored original RP selector. The `improved` preset changes missing-call handling, repair and segment endpoints; the name does not establish that its RP results are better.
>
> <details><summary>Ran a command</summary>
>
> - Ran `@'
> from collections import Counter
> import csv
> from itertools import combinations
> import json
> from pathlib import Path
> import sys
> import zipfile
> import xml.etree.ElementTree as ET
> from openpyxl import load_workbook
> ROOT=Path(__file__).resolve().parents[2]
> sys.path.insert(0,str(ROOT))
> from visual_phaser.project import read_metadata,validate_xlsx
> from visual_phaser.ingestion import sha256
> from visual_phaser.offline import NS,q,sheet_map
> folder=Path(__file__).resolve().parent
> projects={}
> parameters={}
> for preset in ('legacy','improved'):
>     path=folder/preset/'local_siblings_reference.xlsx'
>     validate_xlsx(path)
>     projects[preset]=read_metadata(path)
>     with path.with_name('local_siblings_reference_segments.json').open(encoding='utf-8') as handle:
>         prefix=handle.read(65536)
>     start=prefix.index('{',prefix.index('"parameters"'))
>     parameters[preset]=json.JSONDecoder().raw_decode(prefix[start:])[0]
>     assert parameters[preset]['GENETICS_PRESET']==preset
>     wb=load_workbook(path,read_only=True)
>     try:
>         expected=[' - '.join(pair) for pair in combinations(projects[preset]['siblings'],2)]
>         for chrom,data in projects[preset]['chromosomes'].items():
>             assert data['rp_selection']=='upstream-filtered-bars'
>             assert [wb['Chr'+chrom].cell(t['row'],7).value for t in data['tracks'].values()]==expected
>             assert all(c.alignment.horizontal=='left' for c in wb['Chr'+chrom][2] if isinstance(c.value,(int,float)))
>     finally: wb.close()
>     with zipfile.ZipFile(path) as z:
>         parts={i.filename:z.read(i.filename) for i in z.infolist()}
>     for title,part in sheet_map(parts).items():
>         if not title.startswith('Chr'): continue
>         root=ET.fromstring(parts[part])
>         widths={int(c.get('min')):float(c.get('width')) for c in root.findall('s:cols/s:col',NS)}
>         assert [widths[i] for i in range(2,8)]==[5,11,12,11,13,14]
> a,b=projects['legacy'],projects['improved']
> assert a['siblings']==b['siblings'] and a['map_sha256']==b['map_sha256']
> assert {k:v['sha256'] for k,v in a['kits'].items()}=={k:v['sha256'] for k,v in b['kits'].items()}
> assert {k:v for k,v in parameters['legacy'].items() if k!='GENETICS_PRESET'}=={k:v for k,v in parameters['improved'].items() if k!='GENETICS_PRESET'}
> rows=[]; summary={}; changed=Counter(); observations=0
> for preset,project in projects.items():
>     totals=Counter(); states=Counter(); statuses=Counter()
>     for chrom,data in project['chromosomes'].items():
>         totals['rps']+=len(data['boundaries'])-2
>         totals['tied_rps']+=sum('tied vote' in c['ambiguity'] for c in data['candidates'])
>         rows.append({'preset':preset,'chromosome':int(chrom),'rps':len(data['boundaries'])-2})
>         for track in data['tracks'].values():
>             statuses[track['status']]+=1
>             states.update(s for _,s in track['raw_states'])
>             totals['repairs']+=len(track['repair_log'])
>             for segment in track['segments']:
>                 if segment['reported']: totals['reported_'+segment['type']]+=1
>     summary[preset]=dict(totals,raw_states=dict(states),statuses=dict(statuses))
> for chrom,data in a['chromosomes'].items():
>     for key,track in data['tracks'].items():
>         other=b['chromosomes'][chrom]['tracks'][key]
>         assert len(track['raw_states'])==len(other['raw_states'])
>         for (p,old),(newp,new) in zip(track['raw_states'],other['raw_states']):
>             assert p==newp
>             observations+=1
>             if old!=new: changed[old+' -> '+new]+=1
> mapping=json.loads((folder/'improved'/'kit-file-map.json').read_text())
> assert all(sha256(Path('C:/temp/Visual-phaser')/filename)==b['kits'][kit]['sha256'] for kit,filename in mapping.items())
> result={'same_inputs_and_nonpreset_parameters':True,'source_hashes_unchanged':True,'rp_selector':'upstream-filtered-bars','pair_marker_observations':observations,'raw_classification_changes':dict(changed),'summary':summary,'parameters':parameters,'note':'The improved preset is experimental; higher or lower RP counts do not establish correctness.'}
> (folder/'comparison.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
> with (folder/'rp-counts.csv').open('w',newline='',encoding='utf-8') as handle:
>     writer=csv.DictWriter(handle,fieldnames=['preset','chromosome','rps']); writer.writeheader(); writer.writerows(rows)
> md=['# Matched preset comparison','','Both runs use the same local inputs, resolution 5, thresholds, comparison order, original RP selector and workbook formatting. Only GENETICS_PRESET differs.','','| Metric | Original (legacy) | Experimental (improved) |','|---|---:|---:|']
> for key,title in [('rps','Selected RPs'),('tied_rps','Tied kit assignments'),('reported_HIR','Reported HIR segments'),('reported_FIR','Reported FIR segments'),('repairs','Repair changes')]:
>     md.append('| '+title+' | '+str(summary['legacy'].get(key,0))+' | '+str(summary['improved'].get(key,0))+' |')
> md+=['','The name improved does not certify more accurate phasing or RP placement. Both outputs require review. HIR includes FIR; do not add the two segment counts as exclusive regions. Original DNA files were rehashed and are unchanged.','', 'See rp-counts.csv for chromosome counts and comparison.json for parameters and raw-state changes.']
> (folder/'comparison.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
> print(json.dumps({'summary':summary,'raw_classification_changes':dict(changed),'pair_marker_observations':observations,'same_inputs_and_nonpreset_parameters':True,'source_hashes_unchanged':True}))
> '@ | Set-Content -LiteralPath local-output/preset-comparison/compare.py -Encoding UTF8`
>
> </details>
>
> All 66 comparisons have finished in both runs; the workbooks and reports are still being finalized. One result already differs: the experimental preset reports no qualifying HIR/FIR segment for Tom–Ray on chromosome 19, while legacy reports one or more.
>
> I’ll report the RP counts and other differences directly, without assuming the experimental result is more accurate.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Get-Process python | Select-Object Id,CPU,WorkingSet64
> Get-ChildItem -LiteralPath local-output/preset-comparison/improved -Force | Select-Object Name,Length
> Get-ChildItem -LiteralPath local-output/preset-comparison/legacy -Force | Select-Object Name,Length`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/compare.py`
>
> </details>
>
> Both workbooks are generated. I’m checking that they used identical inputs and non-preset settings, retained the requested layout, and left the DNA files unchanged. The comparison report will list RP and segment counts for each preset.
>
> <details><summary>Ran a command</summary>
>
> - Ran `@'
> from pathlib import Path
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s=s.replace('Original binned RP selection, tolerance suppression and deterministic tied-kit choice were restored per user instruction. Consequently', 'The replacement segment-edge RP selector failed user evaluation of placement and count. Original binned RP selection, tolerance suppression and deterministic tied-kit choice were restored to recover working behavior. Consequently')
> s=s.replace('Current default is legacy, per user instruction; therefore', 'Current default is legacy as the working baseline; therefore')
> s=s.replace('The original genetics are now the default, per user instruction.', 'The original genetics are now the default working baseline.')
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
>
> The comparison confirms that the experimental preset is not ready to replace legacy: it produced **726 RPs versus 252**, with **610 tied kit assignments versus 80**.
>
> Its only raw-classification difference on these files was changing 6,129 missing-call observations from fully matching to UNKNOWN. The experimental scanner splits segments at UNKNOWN calls, contributing to fragmentation. I’ll provide both workbooks and keep legacy as the default.
>
> <details><summary>Ran a command</summary>
>
> - Ran `Copy-Item -LiteralPath local-output/preset-comparison/improved/local_siblings_reference.xlsx -Destination local-output/preset-comparison/improved/improved_genetics.xlsx
> Copy-Item -LiteralPath local-output/preset-comparison/legacy/local_siblings_reference.xlsx -Destination local-output/preset-comparison/legacy/legacy_genetics.xlsx
> @'
> from pathlib import Path
> p=Path('local-output/preset-comparison/comparison.md')
> s=p.read_text(encoding='utf-8')
> s+='''\n[Experimental workbook](improved/improved_genetics.xlsx) | [Matched legacy workbook](legacy/legacy_genetics.xlsx)\n\nThe experimental run changes 6,129 pair-marker observations from limegreen to\ngrey (UNKNOWN). No other raw classification changed on these inputs. Its scanner\nsplits segments at UNKNOWN calls; this contributes to fragmented segments and\nexcess RP candidates. This run does not demonstrate improved RP placement.\nThe default configuration remains legacy.\n'''
> p.write_text(s,encoding='utf-8')
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s+='''\n## Matched legacy versus experimental genetics run\n\nThe earlier segment-edge RP replacement failed the user's evaluation of the\nnumber and placement of RPs. Its replacement by the original selector was a\ncorrection of that failure, not evidence that the experimental method worked.\n\nA fresh pair of local runs now compares legacy and improved genetics with the\nsame inputs, sibling order, resolution 5, thresholds, map, layout and restored\nupstream-filtered-bars RP selector. Both processed all 22 autosomes/66 comparisons.\nInput hashes, non-preset parameters, comparison order, B:G widths and row-2\nalignment were checked; original DNA hashes are unchanged. Private outputs and\nthe full comparison remain under ignored local-output/preset-comparison/.\n\n| Metric | Legacy | Experimental improved |\n|---|---:|---:|\n| Selected RPs | 252 | 726 |\n| Tied kit assignments | 80 | 610 |\n| Reported HIR segments | 141 | 143 |\n| Reported FIR segments | 148 | 808 |\n| Repair changes | 230 | 195 |\n\nThe only raw classification changes on these inputs are 6,129 pair-marker\nobservations changing from fully matching to UNKNOWN, across 1,728,467 compared\npair-marker observations. The improved scanner terminates segments at UNKNOWN\ncalls, contributing to fragmentation and excessive RP suggestions. Repair and\nendpoint rules also differ. One chr19 comparison has no reported segments in the\nexperimental run. More RPs or more segments do not establish greater correctness.\nThe improved preset is an experimental implementation, not a demonstrated\nimprovement in RP placement or a completed biological validation gate. Legacy\nremains the default working baseline. No automated calibration was made to force\nthe experimental count to match the legacy result.\n'''
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

You’re right—the proposed RP replacement failed, and I should have provided a clear comparison before calling anything “improved.”

Both runs are now available:

- [Experimental “improved” workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/improved/improved_genetics.xlsx)
- [Matched legacy workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/legacy/legacy_genetics.xlsx)

Both use the restored original RP selector and identical settings otherwise.

| Result | Legacy | Experimental |
|---|---:|---:|
| RPs | 252 | 726 |
| Tied kit assignments | 80 | 610 |
| Reported FIR segments | 148 | 808 |

The experimental scanner splits segments at UNKNOWN calls, contributing to fragmentation. **This is not a demonstrated improvement in RP placement.** Legacy remains the default.

[Full comparison](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/comparison.md)

> what improvements could be made to the original RP selector? The original is very close to perfectly correct, with only a few possible missed RPs
>
> experimental scanner should NOT split segments at UNKNOWN calls, they should be ignored and possibly marked in grey in the graphics
>
> Also the FIR-HIR-NIR colors should be orage-blue-black (not grey)

<details><summary>3 previous messages</summary>

> I’ll keep the original RP selector as the baseline and look for ways to flag possible missed points without changing its existing calls. I’ll also make the experimental scanner ignore UNKNOWN calls and restore orange/blue/black for the FIR/HIR/NIR band, with grey reserved for missing data.
>
> <details><summary>Edited 4 files, ran 3 commands</summary>
>
> - Ran `Get-Content visual_phaser/genetics.py | Select-Object -Skip 70 -First 91; Get-Content visual_phaser/render.py | Select-Object -First 105; Get-Content tests/test_fork_genetics.py | Select-Object -Skip 20 -First 62; Get-Content tests/test_fork_render.py | Select-Object -First 52; Get-Content AGENTS.md`
> - Ran `Get-Content tests/test_fork_genetics.py | Select-Object -First 24; Get-Content tests/test_fork_genetics.py | Select-Object -Skip 102 -First 32; Get-Content visual_phaser/recombination.py | Select-Object -First 96; rg -n 'grey|unknown|split' README.md docs/LIBREOFFICE_VERIFICATION.md | Select-Object -First 20`
> - Wrote `./tests/test_fork_genetics.py` (+22 -3)
> - Wrote `./tests/test_fork_render.py` (+17 -0)
> - Wrote `./visual_phaser/genetics.py` (+13 -8)
> - Wrote `./visual_phaser/render.py` (+4 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_genetics.py tests/test_fork_render.py`
>
> </details>
>
> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 9:37 PM.
</details>

> ?

<details><summary>6 previous messages</summary>

> The scanner change is in place: UNKNOWN calls no longer split segments or count as matching SNPs. The lower band now uses orange/blue/black, with grey for missing coverage. The focused tests pass; I’m running the full suite and regenerating the corrected experimental workbook.
>
> For the original RP selector, I’d preserve its accepted calls and add a review list for transitions hidden by binning or suppressed by tolerance. That targets possible missed RPs without adding unverified columns automatically.
>
> <details><summary>Edited a file, ran 4 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output\preset-comparison\improved-ignore-unknown --build GRCh37 --backend offline --genetics-preset improved --siblings Diane Tom Ray`
> - Ran `$env:VP_TEST_LIBREOFFICE='1'
> .\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/preset-comparison/legacy/legacy_genetics.xlsx --output local-output\preset-comparison\legacy-black-nir --resolution 5`
> - Wrote `./tests/test_fork_render.py` (+2 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_render.py`
>
> </details>
>
> The full suite passed: **93 tests passed**, including the LibreOffice round-trip test. The corrected run has reached chromosome 15.
>
> Tests also confirm that UNKNOWN calls do not resolve pending mismatches or extend segment endpoints. Grey remains visible over missing coverage even when a segment continues across it. The original RP selector is unchanged.
>
> <details><summary>Edited a file, ran 3 commands</summary>
>
> - Ran `@'
> from pathlib import Path
> base=Path('local-output/preset-comparison')
> s=(base/'compare.py').read_text(encoding='utf-8-sig')
> s=s.replace("folder/preset/'local_siblings_reference.xlsx'", "folder/('improved-ignore-unknown' if preset=='improved' else 'legacy')/'local_siblings_reference.xlsx'")
> s=s.replace("folder/'improved'/'kit-file-map.json'", "folder/'improved-ignore-unknown'/'kit-file-map.json'")
> s=s.replace("folder/'comparison.json'", "folder/'corrected-comparison.json'")
> s=s.replace("folder/'rp-counts.csv'", "folder/'corrected-rp-counts.csv'")
> s=s.replace("folder/'comparison.md'", "folder/'corrected-comparison.md'")
> (base/'compare_corrected.py').write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/compare_corrected.py`
> - Wrote `./README.md` (+5 -0)
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check
> .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests Visual_Phaser.V1.3.2.py`
>
> </details>
>
> The corrected experimental run has **244 RPs**, down from 726, versus **252** in legacy. UNKNOWN calls no longer fragment the segments. That fixes the identified defect, but the closer count alone does not establish better placement, so legacy remains the baseline.
>
> I’m finishing the colour checks and a list of coordinate differences for review.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Copy-Item -LiteralPath local-output/preset-comparison/improved-ignore-unknown/local_siblings_reference.xlsx -Destination local-output/preset-comparison/improved-ignore-unknown/improved_ignore_unknown.xlsx
> @'
> from collections import Counter,defaultdict
> from io import BytesIO
> from pathlib import Path
> import csv,json
> from openpyxl import load_workbook
> from PIL import Image
> root=Path('local-output/preset-comparison')
> paths={'legacy':root/'legacy-black-nir'/'legacy_genetics.xlsx','corrected':root/'improved-ignore-unknown'/'improved_ignore_unknown.xlsx'}
> points={}; palettes={}
> for preset,path in paths.items():
>     wb=load_workbook(path,read_only=True); grouped=defaultdict(list)
>     for row in list(wb['VP Boundaries'].values)[1:]: grouped[int(row[0])].append(int(row[2]))
>     points[preset]={(chrom,bp) for chrom,bps in grouped.items() for bp in sorted(bps)[1:-1]}
>     wb.close(); wb=load_workbook(path); palette=Counter()
>     try:
>         for ws in wb:
>             if not ws.title.startswith('Chr'): continue
>             assert len(ws._images)==4
>             for image in ws._images:
>                 if image.anchor._from.row==0: continue
>                 with Image.open(BytesIO(image._data())) as im: palette.update(im.crop((0,20,im.width,im.height)).getdata())
>     finally: wb.close()
>     assert set(palette) <= {(255,165,0),(0,0,255),(0,0,0),(128,128,128)}
>     assert palette[(0,0,0)]>0 and palette[(255,165,0)]>0 and palette[(0,0,255)]>0
>     palettes[preset]={str(k):v for k,v in palette.items()}
> old,new=points['legacy'],points['corrected']
> record={'legacy_rps':len(old),'corrected_rps':len(new),'exact_shared_bp':len(old&new),'legacy_only_exact_bp':len(old-new),'corrected_only_exact_bp':len(new-old),'note':'Exact coordinate differences may be shifted representations of the same event; they are not confirmed missing or extra crossovers.','segment_band_palette_pixels':palettes}
> (root/'unknown-fix-validation.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
> with (root/'rp-coordinate-differences.csv').open('w',newline='',encoding='utf-8') as f:
>     writer=csv.writer(f); writer.writerow(['chromosome','bp','present_in'])
>     for chr_,bp in sorted(old^new): writer.writerow([chr_,bp,'legacy' if (chr_,bp) in old else 'corrected experimental'])
> print(json.dumps({k:v for k,v in record.items() if k!='segment_band_palette_pixels'}))
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `@'
> from pathlib import Path
> p=Path('local-output/preset-comparison/corrected-comparison.md')
> s=p.read_text(encoding='utf-8')
> s+='''\nThis corrected run ignores UNKNOWN calls during segment scanning. They do not\ncount as support, split segments, resolve a pending mismatch, or extend endpoints.\nThe lower band uses FIR orange, HIR blue, NIR/unreported black and UNKNOWN grey.\nThe upper SNP-state colors remain unchanged.\n\n[Corrected experimental workbook](improved-ignore-unknown/improved_ignore_unknown.xlsx) | [Legacy with corrected palette](legacy-black-nir/legacy_genetics.xlsx)\n\n210 selected BP coordinates match exactly; 42 occur only at exact legacy\ncoordinates and 34 only at corrected experimental coordinates. These differences\ninclude possible shifts of the same event and are not certified missing or extra\ncrossovers. See rp-coordinate-differences.csv for manual review. Legacy remains\nthe default; no automatic changes were made to the original RP selector.\n'''
> p.write_text(s,encoding='utf-8')
> p=Path('docs/IMPLEMENTATION_STATUS.md')
> s=p.read_text(encoding='utf-8')
> s+='''\n## UNKNOWN handling and segment palette corrected\n\nPer user instruction, UNKNOWN calls are ignored by the experimental FIR/HIR\nscanner rather than treated as segment breaks. They add no matching SNP support,\ndo not clear pending mismatches and cannot extend endpoints. FIR and HIR scanners\nnow give the same result as removing UNKNOWN rows at fixed known-marker positions.\nRaw UNKNOWN observations remain recorded and missing coverage remains grey in\nrendering, including when a supported segment continues across the missing span.\nSegment colors are FIR orange / HIR blue / observed nonreported regions black.\nThe separate upper SNP-state palette is unchanged.\n\nThe original RP selector is unchanged and remains the baseline. Its sensible next\nimprovements are review-only diagnostics for transitions hidden by bins or\nsuppressed by tolerance, cross-pair support checks and informative-marker boundary\nintervals. No such diagnostic event was automatically promoted into an extra RP.\n\nFull suite with actual LibreOffice opted in: 93 passed, 1 skipped (42.34 s);\nadditional focused palette checks pass. A new 22-autosome local experimental run\nproduces 244 RPs instead of the failed 726, compared with 252 legacy RPs. Reported\nFIR/HIR segment counts are now 149/107 versus 148/141 in legacy. Two experimental\ncomparisons report no qualifying segment; this does not prove no shared DNA.\n210 selected BP coordinates are identical, with 42 legacy-only and 34 experimental-\nonly exact coordinates; possible coordinate shifts must be reviewed rather than\ninterpreted as confirmed missing/extra crossovers. The corrected experimental\npreset is not independently certified to improve RP placement. Legacy remains\nthe default. Source DNA hashes and matched non-preset parameters were verified.\nPrivate outputs remain under ignored local-output/preset-comparison/.\nBoth new workbooks were checked for one continuous image per comparison and the\nrequested lower-band palette across all autosomes. Earlier failed runs remain\navailable and were not overwritten.\n'''
> p.write_text(s,encoding='utf-8')
> p=Path('CHANGELOG.md')
> s=p.read_text(encoding='utf-8')
> s+='''\nFix experimental scanning: UNKNOWN calls are ignored without adding support,\nsplitting segments or resolving pending mismatches. Restore orange/blue/black\nsegment colors with grey reserved for missing coverage; keep SNP-state colors.\nOriginal RP selection is unchanged.\n'''
> p.write_text(s,encoding='utf-8')
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

I’d preserve the original selector’s accepted calls and add:

- A review list of transitions hidden by binning or suppressed by tolerance.
- Cross-checks for changes in two comparisons sharing the same sibling.
- Placement intervals bounded by the last informative SNP before a transition and the first after it.

These should flag possible misses without automatically adding RPs.

Your corrections are implemented:

- UNKNOWN calls are ignored during scanning and contribute no matching support.
- Missing coverage remains grey.
- The lower band uses **FIR orange, HIR blue, NIR black**.

The corrected experimental run now has **244 RPs**, versus **252** in legacy. That fixes the fragmentation problem; it does not establish better placement.

[Corrected experimental workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/improved-ignore-unknown/improved_ignore_unknown.xlsx) · [Legacy workbook with corrected colours](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/legacy-black-nir/legacy_genetics.xlsx)

**93 tests passed**, one optional Excel test skipped. Legacy remains the default.

> **244 RPs**, versus **252** in legacy  what is the diff?

<details><summary>2 previous messages</summary>

> I’ll compare their positions and kit assignments. The net difference is eight, but I’ll separate shifted points from points that appear in only one run.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `Get-Content local-output/preset-comparison/unknown-fix-validation.json | Select-Object -First 12; Get-Content local-output/preset-comparison/corrected-rp-counts.csv | Select-Object -First 6; Get-Content local-output/preset-comparison/rp-coordinate-differences.csv | Select-Object -First 8`
> - Ran `@'
> from collections import Counter
> from pathlib import Path
> from openpyxl import load_workbook,Workbook
> from visual_phaser.project import output_transaction
> root=Path('local-output/preset-comparison')
> files={'legacy':root/'legacy-black-nir'/'legacy_genetics.xlsx','experimental':root/'improved-ignore-unknown'/'improved_ignore_unknown.xlsx'}
> points={}
> for name,path in files.items():
>     wb=load_workbook(path,read_only=True)
>     points[name]={(int(r[1]),int(r[3])):{'lower':r[2],'kit':r[11],'ambiguity':r[9]} for r in list(wb['VP Candidates'].values)[1:] if r[0] is not None}
>     wb.close()
> a,b=points['legacy'],points['experimental']; shared=a.keys()&b.keys()
> changed=[key for key in shared if a[key]['kit']!=b[key]['kit']]
> counts=[]
> for chrom in range(1,23):
>     old={key for key in a if key[0]==chrom}; new={key for key in b if key[0]==chrom}
>     counts.append([chrom,len(old),len(new),len(new)-len(old),len(old&new),len(old-new),len(new-old)])
> report=Workbook(); ws=report.active; ws.title='Counts by chromosome'
> ws.append(['Chromosome','Legacy RPs','Experimental RPs','Net change','Exact shared positions','Legacy-only positions','Experimental-only positions'])
> for row in counts: ws.append(row)
> ws.append(['TOTAL',len(a),len(b),len(b)-len(a),len(shared),len(a.keys()-b.keys()),len(b.keys()-a.keys())])
> ws=report.create_sheet('Coordinate and kit differences')
> ws.append(['Chromosome','Position bp','Difference','Legacy kit','Experimental kit','Legacy lower bp','Experimental lower bp','Legacy ambiguity','Experimental ambiguity'])
> for key in sorted(a.keys()|b.keys()):
>     old,new=a.get(key),b.get(key)
>     if old and new and old['kit']==new['kit']: continue
>     label='Kit assignment changed' if old and new else 'Legacy-only exact position' if old else 'Experimental-only exact position'
>     ws.append([key[0],key[1],label,old['kit'] if old else None,new['kit'] if new else None,old['lower'] if old else None,new['lower'] if new else None,old['ambiguity'] if old else None,new['ambiguity'] if new else None])
> ws=report.create_sheet('Notes'); ws.append(['Exact coordinate differences can include shifts of the same event. They are not confirmed missed or extra crossovers.'])
> ws.append(['Both runs use the original RP selector. Experimental scanning ignores UNKNOWN calls and also differs in repair and mismatch endpoints.'])
> for ws in report:
>     ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
>     for col in ws.column_dimensions: ws.column_dimensions[col].width=22
> with output_transaction(root) as stage: report.save(stage/'rp_difference_review.xlsx')
> report.close()
> print('Total legacy:',len(a),'experimental:',len(b),'shared:',len(shared),'shared positions with changed kit:',len(changed))
> print('Changed chromosome counts:',[r[:4] for r in counts if r[3]])
> print('Assignment changes:',[(chr_,bp,a[(chr_,bp)]['kit'],b[(chr_,bp)]['kit']) for chr_,bp in sorted(changed)])
> '@ | .\.venv\Scripts\python.exe -`
> - Ran `@'
> from pathlib import Path
> from openpyxl import load_workbook
> from openpyxl.styles import Alignment,Font
> from openpyxl.utils import get_column_letter
> from visual_phaser.project import output_transaction
> path=Path('local-output/preset-comparison/rp_difference_review.xlsx'); wb=load_workbook(path)
> for ws in wb:
>     for col in range(1,ws.max_column+1):
>         values=[len(str(row[col-1].value)) for row in ws.iter_rows() if row[col-1].value is not None]
>         ws.column_dimensions[get_column_letter(col)].width=min(45,max([14]+values)+2)
>     for cell in ws[1]: cell.font=Font(bold=True); cell.alignment=Alignment(wrap_text=True)
>     ws.row_dimensions[1].height=36
> with output_transaction(path.parent) as stage: wb.save(stage/path.name)
> wb.close()
> '@ | .\.venv\Scripts\python.exe -`
>
> </details>
</details>

It’s **not simply eight RPs removed**:

| Comparison at exact BP coordinates | Count |
|---|---:|
| Same position in both runs | 210 |
| Positions present only in legacy | 42 |
| Positions present only in experimental | 34 |
| Net change | −8 |

Some of those 42/34 differences may be **shifted placements of the same event**, rather than missing or additional RPs.

At **5 of the 210 shared positions**, the assigned kit also changed.

The largest count changes are chromosome **17: 14 → 10** and chromosome **6: 15 → 18**.

[Open the detailed difference workbook](/C:/Users/rjs/Documents/GitHub/visual-phaser/local-output/preset-comparison/rp_difference_review.xlsx)—it lists chromosome counts, every differing coordinate and the kit-assignment changes.

> as an example, the RP on chr3 is wrong; the yellow at 91563006 in the Diane-Tom plot is an obvious data problem inb the DNA file, it is in the middle of 3 FIR comparisons  and i thought that the original code filtered some of the out...

<details><summary>8 previous messages</summary>

> I’ll inspect the calls and repair decisions around chr3:91,563,006 in all three comparisons, then check how the original filter handles it.
>
> <details><summary>Ran a command</summary>
>
> - Ran `Get-Content visual_phaser/genetics.py | Select-Object -Skip 42 -First 29; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 564 -First 35; Get-Content VP_configV1.py | Select-Object -Skip 170 -First 35; Get-Content visual_phaser/ingestion.py | Select-Object -Skip 126 -First 13`
>
> </details>
>
> Context compaction
>
> Source: automatic
> Status: completed
>
> <details><summary>Ran 4 commands</summary>
>
> - Ran `Get-Content -LiteralPath 'C:\Users\rjs\.codex\skills\graphify\SKILL.md'; Get-Content -LiteralPath 'AGENTS.md'`
> - Ran `rg -n 'def read_metadata|def repair|repair_log|raw_states' visual_phaser/project.py visual_phaser/genetics.py visual_phaser/runner.py; Get-Content visual_phaser/genetics.py -TotalCount 140; Get-Content local-output/preset-comparison/compare_corrected.py -TotalCount 65; git status --short`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from collections import Counter; import bisect; from pathlib import Path; base=Path('local-output/preset-comparison'); target=91563006
> for preset,folder in [('legacy','legacy'),('improved','improved-ignore-unknown')]:
>  p=read_metadata(base/folder/'local_siblings_reference.xlsx'); d=p['chromosomes']['3']; print(preset,'kit names',[(k,v.get('label')) for k,v in p['kits'].items()]); print('candidates', [c for c in d['candidates'] if abs(c.get('boundary_bp',0)-target)<2000000]);
>  for key,t in d['tracks'].items():
>   rows=t['raw_states']; i=bisect.bisect_left([r[0] for r in rows],target); print('track',key,'row',t.get('row'),'target',rows[i], 'neighbors',rows[i-4:i+5]); print('flanks',Counter(s for _,s in rows[i-37:i]),Counter(s for _,s in rows[i+1:i+38]),'span',rows[i+37][0]-rows[i-37][0]); print('repairs',[x for x in t['repair_log'] if abs(x['bp']-target)<100000]); print('segments',[s for s in t['segments'] if s['start']<target+1000000 and s['end']>target-1000000]);
>  del p
> "`
> - Ran `rg -n '91563006' 'C:\temp\Visual-phaser' local-output/preset-comparison -g '*.csv' -g '*.txt' -g '*.json' --max-count 3`
>
> </details>
>
> Which workbook are you viewing, and is 91,563,006 a number in row 2 or the SNP position? The supplied DNA files have no chr3 marker there; that exact position occurs on chr6.
>
> <details><summary>Ran a command</summary>
>
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from pathlib import Path; import bisect; from collections import Counter
> for folder in ['legacy','improved-ignore-unknown']:
>  p=read_metadata(Path('local-output/preset-comparison')/folder/'local_siblings_reference.xlsx'); d=p['chromosomes']['3']; print(folder,'boundaries',d['boundaries']); print('candidates',d['candidates']); t=next(iter(d['tracks'].values())); print('track keys',t.keys()); rows=t['raw_states']; print('nongreen near91M',[r for r in rows if 85000000<r[0]<96000000 and r[1] not in ['grey','limegreen']]); print('repairs near91M',[r for r in t['repair_log'] if 85000000<r['bp']<96000000])
> "`
>
> </details>
>
> The original code does filter isolated yellow/red calls surrounded by FIR markers. I found a mismatch in this example: the supplied files have no chr3 marker at 91,563,006, and neither comparison workbook has a chr3 RP near that position. I’m checking the workbook labels before changing the filter.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `rg -n 'def repair|firs =|i-firs|i \+ firs|i\+firs' Visual_Phaser.V1.3.2.py; .\.venv\Scripts\python.exe -c "from pathlib import Path; from openpyxl import load_workbook
> for folder in ['legacy','improved-ignore-unknown']:
>  path=Path('local-output/preset-comparison')/folder/'local_siblings_reference.xlsx'; w=load_workbook(path,read_only=True); print(folder)
>  for s in w:
>   if s.title.startswith('Chr'):
>    nums=[c.value for row in s.iter_rows(min_row=2,max_row=2) for c in row if isinstance(c.value,(int,float))]; close=[v for v in nums if abs(v-91563006)<150000];
>    if close: print(s.title,close)
>  w.close()
> "`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from pathlib import Path; import bisect; from collections import Counter
> for folder in ['legacy','improved-ignore-unknown']:
>  p=read_metadata(Path('local-output/preset-comparison')/folder/'local_siblings_reference.xlsx'); d=p['chromosomes']['6']; print(folder,'RP',[c for c in d['candidates'] if abs(c['boundary_bp']-91563006)<150000]);
>  for t in d['tracks'].values():
>   rows=t['raw_states']; i=bisect.bisect_left([r[0] for r in rows],91563006); print(t['label'],'nonFIR +-1Mb',[r for r in rows if abs(r[0]-91563006)<1000000 and r[1] not in ['limegreen','grey']]); print('segments',[{k:s[k] for k in ['type','start','end','reported']} for s in t['segments'] if s['start']<92563006 and s['end']>90563006]);
>   for j in range(max(37,i-150), min(len(rows)-38,i+150)):
>    if rows[j][1] in ['yellow','crimson']:
>     print('deviation',rows[j], 'left',dict(Counter(s for _,s in rows[j-37:j])), 'right',dict(Counter(s for _,s in rows[j+1:j+38])),'span',rows[j+37][0]-rows[j-37][0], 'repair',[r for r in t['repair_log'] if r['bp']==rows[j][0]])
> "`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; import bisect; p=read_metadata('local-output/preset-comparison/improved-ignore-unknown/local_siblings_reference.xlsx'); t=next(iter(p['chromosomes']['6']['tracks'].values())); rows=t['raw_states']; bp=[r[0] for r in rows]; a=bisect.bisect_left(bp,91533657); b=bisect.bisect_left(bp,91648681); print('intervening markers',b-a-1,'distance',bp[b]-bp[a]); print('original source genotypes at two observations')"; rg -n '91533657|91648681' 'C:\temp\Visual-phaser' -g '*.txt'`
>
> </details>
</details>

Yes—the original filter removes isolated yellow/red calls surrounded by FIR. **This example slips through because two suspect calls interfere with each other’s filtering.**

I located the RP at **chr6:91,563,006**, rather than chr3. In Diane–Tom:

- **91,533,657:** raw red call, repaired to yellow.
- **91,648,681:** raw yellow call, left unchanged.
- There are **35 green markers between them**.

The filter requires roughly 37 green markers on each side. Each suspect call falls inside the other’s checking window, so neither qualifies for repair to green. The resulting FIR interruption produces the RP at 91,563,006.

In the other two comparisons, each suspect call occurs alone and **is repaired to green**. That explains why the Diane–Tom interruption looks inconsistent with the surrounding three-way FIR pattern.

Both legacy and experimental runs retain this RP. A useful improvement would be a narrowly bounded filter for **two nearby suspect calls with strong surrounding FIR support**, with every correction logged. This example supports investigating that rule; it doesn’t establish which source genotype is wrong.

> **Which workbook are you viewing, and is 91,563,006 a number in row 2 or the SNP position? The supplied DNA files have no chr3 marker there; that exact position occurs on chr6.**
>
> improved_ignore_unknown.xlsx
> chr6 91563006   in row2

Confirmed—that is the exact RP I traced in **improved_ignore_unknown.xlsx**, **Chr6**, row 2 at **91,563,006**.

It comes from the two nearby suspect calls blocking each other’s FIR repair. The row-2 number is the selected RP boundary, rather than the position of either suspect call.

> it should not have triggered an RP placement

<details><summary>6 previous messages</summary>

> Agreed. Those two suspect calls should not have produced an RP. I’ll add a narrow repair rule for this pattern to the experimental scanner, test that real FIR transitions remain intact, and generate a new workbook for comparison.
>
> <details><summary>Edited 2 files, ran 6 commands</summary>
>
> - Ran `Get-Content tests/test_fork_genetics.py -TotalCount 200; Get-Content tools/run_local_siblings.py -TotalCount 140; Get-Content visual_phaser/runner.py -TotalCount 115; Get-ChildItem graphify-out -ErrorAction SilentlyContinue | Select-Object -First 3 Name`
> - Wrote `./visual_phaser/genetics.py` (+23 -1)
> - Wrote `./tests/test_fork_genetics.py` (+41 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_genetics.py`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output/preset-comparison/improved-paired-repair --build GRCh37 --backend offline --genetics-preset improved --siblings Diane Tom Ray`
> - Ran `Get-Content docs/IMPLEMENTATION_STATUS.md -Tail 55; Get-Content CHANGELOG.md -Tail 35; Get-Content tests/test_recombination.py -TotalCount 155; Get-Content visual_phaser/recombination.py -TotalCount 100`
> - Wrote `./tests/test_fork_genetics.py` (+16 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_genetics.py`
>
> </details>
>
> The new rule repairs exactly two nearby conflicts only when both have a full FIR flank outside the pair and the surrounding span is within `MM_DIST`. It uses the original observations, keeps UNKNOWN calls unchanged, and logs both repairs.
>
> Synthetic tests confirm that this removes the false RP pattern while preserving sustained transitions and cases with insufficient support. The full workbook run is still processing.
>
> <details><summary>Created a file, edited a file, ran 4 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe -m pytest -q; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Ran `Get-Content visual_phaser/project.py -TotalCount 80; Get-Content docs/IMPLEMENTATION_STATUS.md -TotalCount 22`
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; from visual_phaser.project import read_metadata,validate_xlsx; from visual_phaser.ingestion import sha256; import json; from collections import Counter; from openpyxl import load_workbook
> base=Path('local-output/preset-comparison'); newpath=base/'improved-paired-repair/local_siblings_reference.xlsx'
> if not newpath.exists(): print('Workbook not yet published'); raise SystemExit()
> a=read_metadata(base/'improved-ignore-unknown/local_siblings_reference.xlsx'); b=read_metadata(newpath); validate_xlsx(newpath); assert a['map_sha256']==b['map_sha256']; assert a['siblings']==b['siblings']; assert {k:v['sha256'] for k,v in a['kits'].items()}=={k:v['sha256'] for k,v in b['kits'].items()}; assert all(sha256(Path('C:/temp/Visual-phaser')/('MyHeritage_'+k+'_raw_dna.txt'))==v['sha256'] for k,v in b['kits'].items()); old={(int(c),x['boundary_bp']) for c,d in a['chromosomes'].items() for x in d['candidates']}; new={(int(c),x['boundary_bp']) for c,d in b['chromosomes'].items() for x in d['candidates']}; assert (6,91563006) in old and (6,91563006) not in new; target=next(t for t in b['chromosomes']['6']['tracks'].values() if t['pair']==['Diane','Tom']); repairs=[r for r in target['repair_log'] if r['bp'] in [91533657,91648681]]; assert len(repairs)==2 and all(r['after']=='limegreen' and r['rule']=='paired-conflicts-FIR-flanks' for r in repairs); segments=[s for s in target['segments'] if s['type']=='FIR' and s['reported'] and s['start']<91533657 and s['end']>91648681]; assert len(segments)==1; assert all(t['raw_states']==a['chromosomes'][c]['tracks'][key]['raw_states'] for c,d in b['chromosomes'].items() for key,t in d['tracks'].items()); w=load_workbook(newpath,read_only=True); assert 91563006 not in [c.value for c in w['Chr6'][2]]; w.close(); report={'old_rps':len(old),'new_rps':len(new),'removed_coordinates':sorted(old-new),'added_coordinates':sorted(new-old),'paired_repair_calls':sum(r['rule']=='paired-conflicts-FIR-flanks' for d in b['chromosomes'].values() for t in d['tracks'].values() for r in t['repair_log']),'target_repairs':repairs,'target_FIR_segment':segments,'source_hashes_unchanged':True,'raw_states_unchanged':True}; (newpath.parent/'paired-repair-validation.json').write_text(json.dumps(report,indent=2),encoding='utf-8'); print(json.dumps(report,indent=2))"`
> - Wrote `./CHANGELOG.md` (+6 -0)
> - Wrote `./local-output/preset-comparison/validate_paired_repair.py` (+40 -0)
> - Ran `Get-ChildItem local-output/preset-comparison/improved-paired-repair -Force | Select-Object Name,Length`
>
> </details>
>
> The regenerated workbook is ready, and the test suite passes: 98 passed, with the two optional office integration tests skipped. I’m now checking the workbook’s row-2 boundaries to confirm that the reported chr6 RP is gone and to count any other changes from this rule.
>
> <details><summary>Edited a file, ran 2 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/validate_paired_repair.py`
> - Ran `.\.venv\Scripts\python.exe -m compileall -q visual_phaser tests/test_fork_genetics.py; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+25 -0)
>
> </details>
</details>

Fixed in the experimental scanner. **Chr6:91,563,006 no longer gets an RP**, and the surrounding Diane–Tom FIR is continuous.

[Open the regenerated workbook](local-output/preset-comparison/improved-paired-repair/local_siblings_reference.xlsx)

Tests: **98 passed**. DNA files are unchanged. The general repair rule also changes other boundaries, bringing the total from **244 to 245**; those other changes still need review. Legacy behavior remains unchanged.

> chr6 also has a suspiciously small segment near 32659609 in row 2
>
> and chr8 might have a hidden RP near&#x20;
>
> | 139884509 |
> | --------- |
>
> |   |
> | - |

<details><summary>3 previous messages</summary>

> I’ll trace the short chr6 segment near 32,659,609 and check all three chr8 comparisons around 139,884,509 for a transition that the selector may have missed.
>
> <details><summary>Ran 5 commands</summary>
>
> - Ran `Get-Content AGENTS.md; Get-Content visual_phaser/genetics.py -TotalCount 105; Get-Content visual_phaser/recombination.py -TotalCount 95`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from pathlib import Path; from collections import Counter; import bisect
> base=Path('local-output/preset-comparison')
> for folder in ['improved-paired-repair','legacy']:
>  p=read_metadata(base/folder/'local_siblings_reference.xlsx'); print('PRESET',folder)
>  for chrom,bp in [('6',32659609),('8',139884509)]:
>   d=p['chromosomes'][chrom]; print('CHROM',chrom,'boundaries',d['boundaries']); print('near candidates',[c for c in d['candidates'] if abs(c['boundary_bp']-bp)<2000000]);
>   for t in d['tracks'].values():
>    print('PAIR',t['label']); print('segments',[s for s in t['segments'] if s['start']<bp+750000 and s['end']>bp-750000]); rows=t['raw_states']; positions=[r[0] for r in rows]; i=bisect.bisect_left(positions,bp); window=rows[max(0,i-60):i+61]; print('raw +/-60 counts',dict(Counter(s for _,s in window))); print('raw +/-12',rows[max(0,i-12):i+13]); print('near repairs',[r for r in t['repair_log'] if abs(r['bp']-bp)<200000])
> "`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from collections import Counter; import bisect; p=read_metadata('local-output/preset-comparison/improved-paired-repair/local_siblings_reference.xlsx')
> for chrom,bp in [('6',32659609),('8',139884509)]:
>  d=p['chromosomes'][chrom]; print('CHROM',chrom,'nearRPs',[(c['boundary_bp'],c['evidence'],c['assigned_kit']) for c in d['candidates'] if abs(c['boundary_bp']-bp)<1500000]);
>  for t in d['tracks'].values():
>   print(t['label'],'segments',[(s['type'],s['start'],s['end'],s['snps'],round(s['cm'],4) if s['cm'] is not None else None,s['reported']) for s in t['segments'] if s['start']<bp+750000 and s['end']>bp-750000 and (s['reported'] or s['type']=='HIR' or s['snps']>75)]); rows=t['raw_states']; i=bisect.bisect_left([r[0] for r in rows],bp); print('red calls +/-1Mb',[r[0] for r in rows if abs(r[0]-bp)<1000000 and r[1]=='crimson']); print('100kb blocks',[(bp+offset,dict(Counter(s for pos,s in rows if bp+offset<=pos<bp+offset+100000))) for offset in [-400000,-300000,-200000,-100000,0,100000,200000,300000,400000]]); print('repairs',[(r['bp'],r['before'],r['after']) for r in t['repair_log'] if abs(r['bp']-bp)<400000])
> "`
> - Ran `rg -n 'def scan_genomes|mm_dist|last_mm|mismatch' Visual_Phaser.V1.3.2.py | Select-Object -First 35; Get-Content Visual_Phaser.V1.3.2.py | Select-Object -Skip 410 -First 153; Get-Content visual_phaser/genetics.py | Select-Object -Skip 100 -First 80`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; import numpy as np; from collections import Counter; p=read_metadata('local-output/preset-comparison/improved-paired-repair/local_siblings_reference.xlsx')
> for chrom,bp in [('6',32659609),('8',139884509)]:
>  d=p['chromosomes'][chrom]; print('CHROM',chrom)
>  for t in d['tracks'].values():
>   rows=t['raw_states']; print(t['label']);
>   if chrom=='6':
>    sub=[r for r in rows if 31978746<r[0]<32659607]; print('between red calls',len(sub),dict(Counter(s for _,s in sub))); continue
>   print('FIR >=20SNPs',[(s['start'],s['end'],s['snps'],round(s['cm'],4),s['reported']) for s in t['segments'] if s['type']=='FIR' and s['end']>138500000 and s['start']<140500000 and s['snps']>=20]); print('raw blocks',[(lo,dict(Counter(s for pos,s in rows if lo<=pos<lo+100000))) for lo in range(138800000,140500000,100000)])
>  positions=np.array(sorted(set.intersection(*[set(pos for pos,s in t['raw_states']) for t in d['tracks'].values()]))); div=len(positions)//5000; sample=positions[np.minimum(np.arange(div-1,len(positions)+div-1,div),len(positions)-1)]; print('div',div)
>  for t in d['tracks'].values():
>   bars=np.full(len(sample),'none',dtype=object)
>   for kind in ['HIR','FIR']:
>    for s in t['segments']:
>     if s['reported'] and s['type']==kind: bars[(sample>=s['start'])&(sample<=s['end'])]=kind
>   print('bar events',t['label'],[(int(i),int(sample[i]),str(bars[i-1])+' -> '+str(bars[i])) for i in np.flatnonzero(bars[1:]!=bars[:-1])+1 if abs(int(sample[i])-bp)<1500000])
> "`
>
> </details>
>
> The chr6 segment is an artifact of the experimental scanner: two red calls about 681 kb apart make it discard the 1,023 matching markers between them, creating a false gap and two RP columns.
>
> On chr8, 139,884,509 is already selected. A second transition at about 140,272,489 is merged into that same RP because it falls within the selector’s tolerance. I’m checking whether these look like separate events or two estimates of one event.
</details>

**The chr6 short segment is a false gap.** Two red calls, 681 kb apart, cause the experimental scanner to discard **1,023 matching markers between them**. That creates spurious RPs at **32,017,173** and **32,659,609**. The nearby **32,901,351** RP has separate support from two comparisons.

**Chr8 already has an RP at 139,884,509.** However, the selector combines two transitions:

| Comparison | Transition position |
|---|---:|
| Diane–Tom: enters reported HIR | 139,884,509 |
| Diane–Ray: enters FIR | 140,272,489 |

They are **388 kb apart**, but only **17 marker bins apart**, within the configured 25-bin grouping tolerance. That could conceal a separate event, although these observations alone don’t establish two genuine RPs.

These expose two distinct weaknesses: the experimental scanner discards supported HIR between conflicts, and the original selector can group physically distant transitions together.

> where does the 25-bin grouping tolerance come from? That region of chr8 does create a phasing-assignment conflict from experience
>
> try to fix both

<details><summary>25 previous messages</summary>

> The 25-bin tolerance comes from `ARP_TOLERANCE × RESOLUTION`: the current values are `5 × 5`. It groups transitions by marker bins, so the physical distance varies with marker density.
>
> I’ll fix the chr6 loss of supported HIR and work on separating the chr8 transitions so they can receive distinct kit assignments. Then I’ll regenerate the workbook and check the effects elsewhere.
>
> <details><summary>Edited 6 files, ran 7 commands</summary>
>
> - Ran `Get-Content AGENTS.md; rg -n 'ARP_TOLERANCE|RESOLUTION|RP_' VP_configV1.py visual_phaser/runner.py executable_py2exe/VP_configV1.py; Get-Content visual_phaser/genetics.py | Select-Object -Skip 135 -First 48; Get-Content tests/test_fork_genetics.py -TotalCount 115; Get-Content visual_phaser/recombination.py`
> - Ran `Get-Content visual_phaser/runner.py | Select-Object -Skip 202 -First 62; Get-Content tools/rebuild_local_reference.py | Select-Object -First 125; Get-Content VP_configV1.py | Select-Object -Skip 155 -First 20`
> - Wrote `./visual_phaser/genetics.py` (+6 -0)
> - Wrote `./visual_phaser/recombination.py` (+22 -4)
> - Wrote `./visual_phaser/runner.py` (+5 -1)
> - Ran `Get-Content visual_phaser/genetics.py | Select-Object -Skip 125 -First 55; Get-Content tools/rebuild_local_reference.py -TotalCount 28; Get-Content tests/test_recombination.py -Tail 10`
> - Wrote `./visual_phaser/genetics.py` (+4 -4)
> - Wrote `./tools/rebuild_local_reference.py` (+2 -1)
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; p=Path('VP_configV1.py'); s=p.read_text(); s=s.replace('RP_MIN_SNPS = 75  # Stable segment support for candidate edges; no cM reporting cutoff.', 'RP_MIN_SNPS = 75  # Stable segment support for candidate edges; no cM reporting cutoff.\n# Experimental preset: nearby bar events must also be within this physical span.\n# This is a reviewable heuristic; None restores marker-bin-only grouping.\nRP_MAX_GROUP_BP = 100000'); p.write_bytes(s.replace('\n','\r\n').encode())"`
> - Wrote `./tests/test_fork_genetics.py` (+24 -0)
> - Wrote `./tests/test_recombination.py` (+25 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_genetics.py tests/test_recombination.py`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Ran `.\.venv\Scripts\python.exe tools/run_local_siblings.py C:\temp\Visual-phaser --output local-output/preset-comparison/improved-hir-recovery-bp-groups --build GRCh37 --backend offline --genetics-preset improved --siblings Diane Tom Ray`
>
> </details>
>
> The focused tests pass for both changes. The scanner now clears an old pending mismatch after more than `HIR_SNP_MIN` matching calls; UNKNOWN calls do not count toward that recovery.
>
> For experimental RP grouping, I added a configurable 100 kb cap alongside the existing bin tolerance. This separates the two chr8 transitions. Their individual kit votes are tied, so they will be marked unresolved instead of borrowing votes from each other. The full run will show how broadly these rules affect the workbook.
>
> <details><summary>Created a file, edited 4 files, ran 4 commands</summary>
>
> - Ran `rg -n 'GENETICS_PRESET|ARP_TOLERANCE|experimental' README.md docs/MIGRATION.md; Get-Content tools/rebuild_local_reference.py | Select-Object -Skip 70 -First 18; Get-Content tests/test_recombination.py -TotalCount 58`
> - Ran `Get-Content README.md | Select-Object -Skip 77 -First 26`
> - Wrote `./visual_phaser/recombination.py` (+5 -1)
> - Wrote `./CHANGELOG.md` (+8 -0)
> - Wrote `./README.md` (+10 -0)
> - Wrote `./local-output/preset-comparison/validate_hir_bp_groups.py` (+46 -0)
> - Ran `.\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Ran `Get-ChildItem local-output/preset-comparison/improved-hir-recovery-bp-groups -Force | Select-Object Name,Length`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+25 -0)
>
> </details>
>
> All 102 tests pass. The 22-chromosome run has finished the DNA comparisons and is writing the workbook. I’ll verify that chr6’s false RP pair is gone and that chr8 has two separate columns with independent assignment evidence.
>
> <details><summary>Ran 3 commands</summary>
>
> - Ran `Get-ChildItem local-output/preset-comparison/improved-hir-recovery-bp-groups -Force | Select-Object Name,Length`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/validate_hir_bp_groups.py`
> - Ran `rg -n 'RP_MAX_GROUP_BP|GENETICS_PRESET|ARP_TOLERANCE =|RESOLUTION =' VP_configV1.py; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
>
> </details>
>
> The first full run fixes both reported regions, but the blanket 100 kb cap raises the total from 245 to 300 RPs. That is too broad a change to accept without refinement.
>
> I’m narrowing the rule so complementary FIR transitions can still group as before, while physically separated transitions of different types—such as the chr8 HIR entry and FIR entry—remain separate.
>
> <details><summary>Edited 2 files, ran 2 commands</summary>
>
> - Wrote `./visual_phaser/recombination.py` (+13 -5)
> - Wrote `./tests/test_recombination.py` (+4 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_recombination.py; .\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from visual_phaser.recombination import select_recombination_points; p=read_metadata('local-output/preset-comparison/improved-hir-recovery-bp-groups/local_siblings_reference.xlsx'); total=0
> for c,d in p['chromosomes'].items():
>  candidates,bounds=select_recombination_points(d,p['siblings'],[],[],resolution=5,tolerance=5,max_group_bp=100000);total+=len(candidates)
>  if c in ['6','8']: print(c,[(v['boundary_bp'],v['assigned_kit']) for v in candidates])
> print('Total',total)"`
> - Wrote `./visual_phaser/recombination.py` (+16 -4)
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from visual_phaser.recombination import select_recombination_points; p=read_metadata('local-output/preset-comparison/improved-hir-recovery-bp-groups/local_siblings_reference.xlsx'); total=0
> for c,d in p['chromosomes'].items():
>  candidates,bounds=select_recombination_points(d,p['siblings'],[],[],resolution=5,tolerance=5,max_group_bp=100000);total+=len(candidates)
>  if c in ['6','8']: print(c,[(v['boundary_bp'],v['assigned_kit']) for v in candidates])
> print('Total',total)"`
>
> </details>
>
> ARP_TOLERANCE should deterine tolerance independently of RESOLUTION
> And I see RESOLUTION is back to 1 in the VP_configv1
> RESOLUTION = 1
>
> Agreed—`RESOLUTION` should control display width, not RP grouping tolerance. I’ll separate those controls.
>
> The `RESOLUTION = 1` you found is in another config copy, `executable_py2exe/VP_configV1.py`; the root config used for these runs is still 5. I’ll align the copies to 5 as well.
>
> For independent RP tolerance, I propose that ARP_TOLERANCE = 5 mean five bins on a fixed marker grid, while RESOLUTION changes only graphic width. Would you prefer tolerance expressed as a physical distance in kb instead?
> - Use fixed marker bins
> - Use physical distance in kb
>
> <details><summary>Edited a file, ran 2 commands</summary>
>
> - Ran `rg --files -g '*configV1.py' -g '*ConfigV1.py'; Get-Content visual_phaser/recombination.py -TotalCount 115; rg -n 'tolerance=|resolution=' tests/test_recombination.py`
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; import re
> for p in Path('.').rglob('VP_configV1.py'):
>  if '.venv' in p.parts or 'local-output' in p.parts: continue
>  s=p.read_text(); updated=re.sub(r'(?m)^RESOLUTION = [0-9.]+', 'RESOLUTION = 5',s)
>  if updated!=s: p.write_bytes(updated.replace('\n','\r\n').encode()); print(p)
> "`
> - Wrote `./tests/test_recombination.py` (+11 -5)
>
> </details>
>
> I’ll use a fixed marker grid so changing `RESOLUTION` cannot change RP locations or grouping. To preserve the previous effective tolerance, I’ll make the old `5 × 5` value explicit as `ARP_TOLERANCE = 25`; you can then adjust it directly. All three config copies now have `RESOLUTION = 5`.
>
> The refined split rule also requires enough informative markers between the transitions. That avoids treating a long gap with little data as evidence for two events.
>
> <details><summary>Edited 8 files, ran 8 commands</summary>
>
> - Wrote `./visual_phaser/recombination.py` (+6 -3)
> - Wrote `./visual_phaser/runner.py` (+6 -1)
> - Wrote `./tools/rebuild_local_reference.py` (+5 -1)
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; import re
> for p in Path('.').rglob('VP_configV1.py'):
>  if '.venv' in p.parts or 'local-output' in p.parts: continue
>  s=p.read_text(); s=re.sub(r'(?m)^ARP_TOLERANCE = [0-9.]+', 'ARP_TOLERANCE = 25',s)
>  if 'RP_BIN_COUNT =' not in s: s+='\n# RP selection grid and tolerance are independent of display RESOLUTION.\nRP_BIN_COUNT = 5000\n'
>  p.write_bytes(s.replace('\n','\r\n').encode())
> p=Path('VP_configV1.py'); s=p.read_text(); s=s.replace('Original marker-bin resolution and track width multiplier.', 'Display width multiplier; independent of RP selection and tolerance.'); s=s.replace('Original nearby-event grouping distance, multiplied by RESOLUTION', 'Nearby-event grouping distance on the fixed RP_BIN_COUNT marker grid'); s=s.replace('RP_MIN_SNPS = 75  # Stable segment support for candidate edges; no cM reporting cutoff.', 'RP_MIN_SNPS = 75  # Diagnostic support and minimum intervening support for experimental RP splits.'); p.write_bytes(s.replace('\n','\r\n').encode())"`
> - Wrote `./tests/test_recombination.py` (+4 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_recombination.py tests/test_fork_genetics.py; Get-Content tools/rebuild_local_reference.py | Select-Object -Skip 24 -First 27; Get-Content VP_configV1.py | Select-Object -Skip 39 -First 12`
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/preset-comparison/improved-hir-recovery-bp-groups/local_siblings_reference.xlsx --output local-output/preset-comparison/improved-independent-tolerance --resolution 5 --arp-tolerance 25`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./local-output/preset-comparison/validate_hir_bp_groups.py` (+2 -2)
> - Ran ``.\.venv\Scripts\python.exe -c "from pathlib import Path
> p=Path('README.md'); s=p.read_text(); start=s.index('Experimental (`improved`) grouping additionally'); end=s.index('\nBy default all **22 autosomes**',start); s=s[:start]+'''RP grouping uses a fixed `RP_BIN_COUNT = 5000` marker grid. `RESOLUTION` changes
> only display width; it no longer changes the selection grid or multiplies
> `ARP_TOLERANCE`. The current explicit tolerance is 25 bins, preserving the former
> 5 * 5 setting. Adjust it directly regardless of graphic width.
>
> Experimental (`improved`) grouping separates different transition families
> (HIR entry/exit versus FIR changes) when they are more than `RP_MAX_GROUP_BP`
> (100,000 bp) apart and both affected pairs have more than `RP_MIN_SNPS`
> informative markers between them. Complementary FIR edges retain ordinary
> bin grouping. These are configurable heuristics, not validated biological
> crossover distances; `None` restores bin-only grouping. Separated events vote
> independently, and distance-split ties have no automatic kit label.
> Experimental HIR scanning clears an old pending conflict after more than
> `HIR_SNP_MIN` informative matching calls establish recovery, preserving that
> supported interval when a later conflict occurs.
> ''' +s[end:]; p.write_text(s,encoding='utf-8')
> p=Path('CHANGELOG.md'); s=p.read_text(); start=s.index('Experimental HIR scanning now'); s=s[:start]+'''Experimental HIR scanning now clears a pending conflict after more than
> HIR_SNP_MIN informative matching observations establish recovery. This prevents
> a later conflict from erasing a long supported interval. Experimental RP grouping
> separates physically distant HIR/FIR transition families with sufficient
> intervening informative support; complementary FIR edges retain bin grouping.
> Each event votes in one group. Ties exposed by a split remain unresolved.
>
> Decouple display RESOLUTION from RP selection: use fixed RP_BIN_COUNT = 5000
> and ARP_TOLERANCE directly, without a resolution multiplier. Migrate the former
> 5 * 5 tolerance to explicit ARP_TOLERANCE = 25. Align all three config copies to
> RESOLUTION = 5. Legacy genetics remain the default; these independent display
> and tolerance controls also apply to legacy selection in the Python entry point.
> '''; p.write_text(s,encoding='utf-8')
> "``
> - Ran `Get-Content README.md | Select-Object -Skip 82 -First 32; Get-Content CHANGELOG.md -Tail 14; Get-Content docs/IMPLEMENTATION_STATUS.md -Tail 28`
> - Wrote `./README.md` (+11 -8)
> - Wrote `./CHANGELOG.md` (+9 -4)
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+17 -6)
> - Ran `git status --short; Get-Content executable_py2exe/VP_configV1.py | Select-Object -Skip 145 -First 21; Get-Content tools/rebuild_local_reference.py | Select-Object -Skip 91 -First 20`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/validate_hir_bp_groups.py improved-independent-tolerance`
>
> </details>
>
> **For independent RP tolerance, I propose that ARP_TOLERANCE = 5 mean five bins on a fixed marker grid, while RESOLUTION changes only graphic width. Would you prefer tolerance expressed as a physical distance in kb instead?**
>
> Use physical distance in kb
>
> Understood—`ARP_TOLERANCE` will be a distance in **kb**, independent of `RESOLUTION`.
>
> I’ll compare a few distances before choosing a default. The chr8 transitions are about 388 kb apart, so a tolerance below that will keep them separate.
>
> What physical grouping tolerance should ARP_TOLERANCE use? I suggest starting at 250 kb; the chr8 transitions are 388 kb apart.
> - 250 kb
> - 100 kb
> - Keep numeric value 5 (5 kb)
>
> <details><summary>Ran a command</summary>
>
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; import numpy as np; p=read_metadata('local-output/preset-comparison/improved-hir-recovery-bp-groups/local_siblings_reference.xlsx'); counts={v:0 for v in [5,100,200,250,300,350]}
> for chrom,d in p['chromosomes'].items():
>  tracks=list(d['tracks'].values()); pos=np.array(sorted(set.intersection(*[set(x for x,s in t['raw_states']) for t in tracks]))); div=max(1,len(pos)//5000); sample=pos[np.minimum(np.arange(div-1,len(pos)+div-1,div),len(pos)-1)]; events=[]
>  for t in tracks:
>   bars=np.full(len(sample),'none',dtype=object)
>   for kind in ['HIR','FIR']:
>    for seg in t['segments']:
>     if seg['reported'] and seg['type']==kind: bars[(sample>=seg['start'])&(sample<=seg['end'])]=kind
>   events.extend(int(sample[i]) for i in np.flatnonzero(bars[1:]!=bars[:-1])+1)
>  for kb in counts:
>   anchors=[int(pos[0])]
>   for bp in sorted(set(events)):
>    if not any(abs(bp-a)<kb*1000 for a in anchors): anchors.append(bp)
>   counts[kb]+=len(anchors)-1
> print(counts)"`
>
> </details>
>
> **What physical grouping tolerance should ARP_TOLERANCE use? I suggest starting at 250 kb; the chr8 transitions are 388 kb apart.**
>
> 250 kb
>
> I’ll set `ARP_TOLERANCE = 250` kb. With the corrected HIR scanner, that produces 270 candidate RPs in the full dataset and keeps the chr8 transitions separate. I’ll build the final workbook
>
> the goal is RP accuracy regardless of plot width or resolution
>
> Yes—that is the target. I’ll use your chosen **250 kb** tolerance directly on genomic positions and remove plot-bin rounding from RP detection. `RESOLUTION` will affect graphics only.
>
> That also means some row-2 coordinates will move to the actual supporting marker boundaries. I’ll check the chr6 and chr8 cases using those intervals, rather than trying to preserve the old plotted numbers.
>
> <details><summary>Edited 7 files, ran 6 commands</summary>
>
> - Wrote `./visual_phaser/recombination.py` (+30 -56)
> - Wrote `./visual_phaser/runner.py` (+4 -10)
> - Wrote `./tools/rebuild_local_reference.py` (+7 -5)
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; import re
> for p in Path('.').rglob('VP_configV1.py'):
>  if '.venv' in p.parts or 'local-output' in p.parts: continue
>  s=p.read_text(); s=re.sub(r'(?m)^ARP_TOLERANCE = [0-9.]+', 'ARP_TOLERANCE = 250',s); s=re.sub(r'(?m)^RP_(?:BIN_COUNT|MAX_GROUP_BP) = .*\n?', '',s); s=s.replace('# RP selection grid and tolerance are independent of display RESOLUTION.\n', ''); s=s.replace('# Experimental preset: nearby bar events must also be within this physical span.\n# This is a reviewable heuristic; None restores marker-bin-only grouping.\n', ''); s=s.replace('Nearby-event grouping distance on the fixed RP_BIN_COUNT marker grid\nin marker-bin units.', 'Nearby-event grouping distance in kilobases, independent of RESOLUTION.'); s=s.replace('RP_MIN_SNPS = 75  # Diagnostic support and minimum intervening support for experimental RP splits.', 'RP_MIN_SNPS = 75  # Diagnostic segment-edge support; not the automatic RP grouping tolerance.'); s=re.sub(r'(?m)^# Resolution[^\n]*\n(?:#.*\n)*RESOLUTION = 5', '# Display width multiplier only. RP detection uses genomic positions.\nRESOLUTION = 5',s); s=re.sub(r'(?m)^# When AUTO_REC_PNTS[^\n]*\n(?:#.*\n)*ARP_TOLERANCE = 250', '# Physical RP grouping tolerance in kb, independent of display RESOLUTION.\nARP_TOLERANCE = 250',s); p.write_bytes(s.replace('\n','\r\n').encode())
> "`
> - Wrote `./tests/test_recombination.py` (+15 -15)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q tests/test_fork_genetics.py tests/test_recombination.py`
> - Wrote `./tests/test_recombination.py` (+7 -2)
> - Ran `.\.venv\Scripts\python.exe tools/rebuild_local_reference.py local-output/preset-comparison/improved-hir-recovery-bp-groups/local_siblings_reference.xlsx --output local-output/preset-comparison/improved-physical-250kb --resolution 5 --arp-tolerance 250 --tolerance-units kb`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./README.md` (+9 -12)
> - Wrote `./CHANGELOG.md` (+8 -9)
> - Wrote `./local-output/preset-comparison/validate_hir_bp_groups.py` (+4 -4)
> - Ran `rg -n --no-ignore 'RESOLUTION =|ARP_TOLERANCE =|RP_BIN_COUNT|RP_MAX_GROUP_BP' VP_configV1.py executable_py2exe/VP_configV1.py executable_py2exe/VP_Config_GUI/VP_configV1.py; Get-Content VP_configV1.py | Select-Object -Skip 40 -First 13; Get-Content docs/IMPLEMENTATION_STATUS.md -Tail 48`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/validate_hir_bp_groups.py improved-physical-250kb`
>
> </details>
>
> The new workbook is ready. The reported chr6 false RP pair is gone, and chr8 now has separate boundaries at **139,879,572** and **140,272,411**—the supporting marker positions, without plot-bin rounding.
>
> The run has 276 RPs overall. That increase needs review; it does not by itself establish better accuracy. I’m finishing the checks that changing display resolution leaves every RP unchanged.
>
> <details><summary>Edited 4 files, ran 6 commands</summary>
>
> - Wrote `./tests/test_recombination.py` (+11 -0)
> - Wrote `./local-output/preset-comparison/validate_hir_bp_groups.py` (+6 -1)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q; rg -n 'RESOLUTION|ARP_TOLERANCE' VP_Config_GUI.py | Select-Object -Last 12`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+31 -22)
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; import re
> for p in Path('.').rglob('VP_configV1.py'):
>  if '.venv' in p.parts or 'local-output' in p.parts: continue
>  s=p.read_text(); s=s.replace('Distinct pairs vote; tied votes use the original first-kit choice and are flagged\nfor review.', 'Distinct pairs vote; tied votes remain unresolved and are flagged for review.'); s=re.sub(r'(?ms)^ARP_TOLERANCE:.*?(?=^AUTO_RP_ASSIGN:)', 'ARP_TOLERANCE: Physical RP grouping distance in kb, independent of plot width\nand RESOLUTION. Current value: 250 kb.\n\n',s); p.write_bytes(s.replace('\n','\r\n').encode())
> "`
> - Ran `.\.venv\Scripts\python.exe local-output/preset-comparison/validate_hir_bp_groups.py improved-physical-250kb`
> - Ran `rg -n 'ARP_TOLERANCE|RESOLUTION|pixel|Tolerance|Resolution|tolerance' VP_Config_GUI.py | Select-Object -Last 24; .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Ran `Get-Content VP_Config_GUI.py | Select-Object -Skip 680 -First 23; rg -n 'ARP_TOLERANCE|RESOLUTION' tests/test_fork_adapters.py`
> - Wrote `./VP_Config_GUI.py` (+4 -4)
> - Wrote `./VP_Config_GUI.py` (+3 -3)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q; .\.venv\Scripts\python.exe -m compileall -q visual_phaser tools tests VP_Config_GUI.py; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+7 -0)
>
> </details>
</details>

Implemented: RP detection now uses **genomic marker positions**, independent of plot width or resolution.

- `ARP_TOLERANCE = 250` means **250 kb**.
- All three config copies have `RESOLUTION = 5`.
- Verified identical RP boundaries at resolutions **1, 5 and 10** across all chromosomes.
- Chr6’s false gap is removed.
- Chr8 has separate boundaries at **139,879,572** and **140,272,411**, with unresolved kit votes flagged.

[Open the new workbook](./local-output/preset-comparison/improved-physical-250kb/local_siblings_reference.xlsx)

It contains **276 RPs**; other changed calls still need review. **103 tests passed**, two optional integrations skipped. Existing compiled EXEs have not been rebuilt.

> why are there three config copies

<details><summary>2 previous messages</summary>

> I’ll check how each config is loaded and packaged so I can explain which copy belongs to which entry point.
>
> <details><summary>Ran a command</summary>
>
> - Ran `Get-ChildItem executable_py2exe -Force | Select-Object Name,Mode; rg -n --no-ignore -g '*.py' -g '*.md' -g '*.bat' -g '*.spec' -g '!local-output/**' -g '!.venv/**' 'import VP_configV1|from VP_configV1|VP_Config_GUI|py2exe|VP_configV1.py' README.md setup.py VP_Config_GUI.py Visual_Phaser.V1.3.2.py executable_py2exe tools 2>$null`
>
> </details>
</details>

They come from the source project and two executable packaging locations:

| File | Purpose |
|---|---|
| `VP_configV1.py` | Main Python configuration; used for our recent runs |
| `executable_py2exe/VP_configV1.py` | Configuration distributed with the processor executable |
| `executable_py2exe/VP_Config_GUI/VP_configV1.py` | Configuration bundled with the standalone GUI |

**They are separate files and do not automatically stay synchronized.** That explains why the executable-folder copy still showed `RESOLUTION = 1`.

For current development, edit the [root configuration](./VP_configV1.py). The GUI can also load an explicitly selected config.

We should maintain one authoritative root config and generate the packaging copies during builds. Updating all three manually, as I just did, leaves room for future inconsistencies.

> yes

<details><summary>6 previous messages</summary>

> I’ll make the root config authoritative and have the packaging scripts copy it into release folders during builds.
>
> <details><summary>Ran 2 commands</summary>
>
> - Ran `Get-Content AGENTS.md; Get-Content setup.py; Get-Content executable_py2exe/build_vp_config_gui_release.ps1; Get-Content executable_py2exe/VP_Config_GUI.spec; Get-Content executable_py2exe/Visual_Phaser.V2.0.spec; Get-Content .gitignore; Get-Content tests/test_fork_adapters.py -TotalCount 100`
> - Ran `Get-Content Visual_Phaser.V1.3.2.py -TotalCount 75; Get-Content VP_Config_GUI.py | Select-Object -Skip 893 -First 24; Get-Content executable_py2exe/Visual_Phaser.V1.2.spec -TotalCount 25; Get-ChildItem tools | Select-Object Name; Get-Item VP_Config_Resources.py -ErrorAction SilentlyContinue | Select-Object Name`
>
> </details>
>
> The GUI release script already copies the root config into its app folder, but the older build script does not consistently stage it. I also found that the GUI can select a config from its working directory.
>
> I’ll standardize packaging and default loading: source runs will use the root config, packaged apps will use the copy beside the executable, and explicitly selected configs will still work.
>
> <details><summary>Created 3 files, edited 7 files, ran 4 commands</summary>
>
> - Wrote `./VP_Config_GUI.py` (+2 -5)
> - Wrote `./Visual_Phaser.V1.3.2.py` (+4 -0)
> - Wrote `./tools/stage_release_config.py` (+37 -0)
> - Wrote `./visual_phaser/config_paths.py` (+8 -0)
> - Wrote `./executable_py2exe/build_vp_config_gui_release.ps1` (+6 -5)
> - Wrote `./setup.py` (+10 -6)
> - Ran `rg -n 'V1.2|V1.3|V2.0|_resolve_startup_config_path|config_path|config_file' VP_Config_GUI.py | Select-Object -Last 25; Get-Content VP_Config_GUI.py -Tail 45; Get-Content setup.py -TotalCount 26; Get-Content visual_phaser/__init__.py`
> - Wrote `./.gitignore` (+6 -0)
> - Wrote `./setup.py` (+0 -7)
> - Wrote `./tests/test_config_packaging.py` (+40 -0)
> - Ran `.\.venv\Scripts\python.exe -c "from pathlib import Path; p=Path('executable_py2exe/build_vp_config_gui_release.ps1'); s=p.read_text().replace('Visual_Phaser.V1.2','Visual_Phaser.V1.3.2'); p.write_bytes(s.replace('\n','\r\n').encode())"; .\.venv\Scripts\python.exe tools/stage_release_config.py; .\.venv\Scripts\python.exe -m pytest -q tests/test_config_packaging.py tests/test_fork_adapters.py`
> - Ran `Get-Content README.md -TotalCount 39; git status --short; Get-Content executable_py2exe/VP_configV1.py -TotalCount 5; Get-Content executable_py2exe/build_vp_config_gui_release.ps1 | Select-Object -Skip 170 -First 32`
> - Wrote `./CHANGELOG.md` (+7 -0)
> - Wrote `./README.md` (+14 -0)
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
>
> </details>
>
> The two packaging copies have been regenerated from the root config and marked as generated defaults. Both build entry points now use the same staging tool.
>
> Default loading also ignores config copies in unrelated working directories. The targeted checks pass, including custom-config loading; I’m running the full suite and checking the build script’s syntax.
>
> <details><summary>Edited 2 files, ran 3 commands</summary>
>
> - Wrote `./Visual_Phaser.V1.3.2.py` (+8 -12)
> - Ran `$vpBuildTokens = $null; $vpBuildErrors = $null; [System.Management.Automation.Language.Parser]::ParseFile((Join-Path (Get-Location) 'executable_py2exe/build_vp_config_gui_release.ps1'), [ref]$vpBuildTokens, [ref]$vpBuildErrors) | Out-Null; if ($vpBuildErrors.Count) { $vpBuildErrors | Format-List; exit 1 }; Write-Output 'Release build script syntax OK'; .\.venv\Scripts\python.exe -m compileall -q setup.py tools/stage_release_config.py visual_phaser/config_paths.py VP_Config_GUI.py Visual_Phaser.V1.3.2.py; git ls-files --others --exclude-standard executable_py2exe; git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
> - Ran `.\.venv\Scripts\python.exe -m pytest -q`
> - Wrote `./docs/IMPLEMENTATION_STATUS.md` (+18 -0)
> - Ran `git -c core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol diff --check`
>
> </details>
</details>

Done. Maintain only the [root VP_configV1.py](./VP_configV1.py).

The two packaging copies are now labeled generated defaults and refreshed automatically during builds. Source runs default to the root config; packaged apps use the config beside their executable. Explicit config selection still works.

**106 tests passed**, two skipped. Executables were not rebuilt.

> in chr2 a segment starts at 168510313 which is also a grey/ignored pixel in ros 5 and 7, is that coincidence or an artifact of algorithm?
>
> User context
>
> Images:
> - `data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAB1wAAAMzCAIAAACN/PeeAAAQAElEQVR4AeydBWAUx/fHd8/i7p5AEpwEd4fi1N1+/+qvgpS605a2vxYrpQr1UqeOOwQCSQgQiLu76/n+v3ebHJezXELwt7xsZt+8eTPzmZmVt5dDwNLWGwQGDBjg6+dvQdzHX+90/TKI25TbvYZO9Bg11+m6R+0XLoc4T73Ha/AElA15coNOcNhdCQoOmb9gwbjx400WnDxl6pw5c01m9UA5cuQoeBs1eoy5sryBfu7QqCgUmTBhYnhEpL7emjS6NmbsWHRhwMBBsI+KHtbfDPA+fcNvvOmmQYMHw8waGT5i5KxZ18Fzv/4DrLE/fxv05brZs0eOHKVzhe7MnDkTLddpLkJi6NCoyVOm6JqBQYEGbeutquEZw83PkGHDh8+eM+fidHD8hAmYAOPGmV4FvdU7C37QTTTA+hmo7wrzEKKvmTZtOkjqa/TTIGxgr597pafD+vTF8pw0eXJUVHRgYFCvd6dveMTw4SOw79JzRGRkSGjYxZRhw0fMmDnTynqnTZ8OuZjNo7qIABEgApcbAcsnTNyNzJk798477+Ll5ptvxn3X0Khoc73APeHAgYPGT5h4x513/ef//i8yUqN4+JFHZs6aZa6ITm+uJXBx/Q03YK+zNE7gZmzUqNGz58xFRSNHjQoN62Nso6/BhbJPn776GqShgR4JA0HDurzekcFVTGDEiJGjx+Bxauy4cePH43Z54kTcsg4ZGvXY44//97HHHnn00YcffvjBBx964IEHrIQAJ11aoopF11+PPW+JBH+IxHXXzcYk5/V4FMIhlPyhuT0Mbr75Fn4V83scQmlgDw1fi4He4PDimKEWNJJvLb/HIZQGjbk6DleuXGmuIxayzBU5Hz3OgRMnTsKpHoERpCFI4BCPFT12279//94IGpEPInA5EhAwDKOm7bwJpKamlpWWWJCao381/rUOUnvw58qkmOr47Y27Pmv5Zw2k4cD3lWePoGz+hid1gsPuSmFB/tZ//409etRkwUMHD+zYsd1kVg+UCQnx8BYfd9xcWd5APzfp9GkUOXIkJiszQ19vTRpdO37sGLqQmpIM+9OnTqaZAZ6TnfXH778nnz0LM2sk8UTC7t274Dk9LdUa+/O3QV927dyZkBCvc4Xu7NmzBy3XaS5CIinp9KGDB3XNwKBAg7b1VtXwjOHmZ8jJxMSdO3ZcnA4ePXIEEyA21vQq6K3eWfCDbqIB1s9AfVeYhxB9zf79+0BSX6OfBmEDe/3cKz2dm5ON5Xn40KHTp08VFRX2eneyszITE09g36XnzIyM/LzciyknE0/s3bPHynr379sHuZjNo7quOALUYCJw1ROwfMLE3ciO7dt//PEHXrZs2YL7rqTTp8xhwT1hSkry0SMxP/34w9dffZWRoVFs/PzzPbt3myui05trCVz89eef2OssjRO4GYuPj9u5YzsqSoiPz8vNMbbR1+BCmZOTra9BGhrokTAQNKzL6x0ZXMUETpxIiDuOx6ljsXhWxO1yTAxuWc8knf7k448//eSTzz/7bOPGjV98senLL7+0EsLRo5qnV8vGqOLvv/7CnjdDgj9EYteunZjkvB6PQjiEkj80t4fBli2/8auY3+MQSgN7aPhaDPQGhxfHDLWgkXxr+T0OoTRozNVx+PLLL5vriIUsc0XOR49zYEzMYZzqMdmRhiCBQzxW9NhtWlraeUeMyAERuBwJICCsCQrjFwkRIAJXDQHqCBEgAkSACBABIkAEiAARIAJEgAgQASJw9ROgHhKB8yBAQeHzgEdFiQARIAJEgAgQASJABIgAESACF5MA1UUEiAARIAJEgAgQgd4gQEHh3qBIPogAESACRIAIXDgC5JkIEAEiQASIABEgAkSACBABIkAEiECvEqCgcK/i7C1n5IcIEAEiQASIABEgAkSACBABIkAEiAARuPoJUA+JABEgApeGAAWFLw13qpUIEAEiQASIABEgAkTgWiVA/SYCRIAIEAEiQASIABEgApeYQBdB4QZF44asz687uGjSvut0Mj/mhmONO5Wc4hK3naonAkSACFwxBKihRIAIEAEiQASIABEgAkSACBABIkAEiMDVT+BK6WEXQeEz9cnbS3e1qaT6/WFZropJTWqJobiwPhZKEwEiQASIABEgAkSACBABIkAEiMA1SIC6TASIABEgAkTgiiPQRVC4RdkCMe6VUKguUZ+Ob9prnEUaIkAEiAARIAJEgAhc9QSog0SACBABIkAEiAARIAJEgAgQgSuXQBdBYY7hICa7h7hwrSB1X93vJnNJSQSuPgLUIyJABIgAESACRIAIEAEiQASIABEgAkTg6idAPSQCDMNa3JiLuKEhiYmJxhVCiSxjvZWaLoLClr2wLNcmzo9t3GHmeyR2PMpOWJ9t2YflXOs8ZK+f0F6RSfsO5Tkzy5X2Xi5qxuCcJ4Neaw5ac0GbYuT/HHCjLCs7hXIAqJVOTef1vEqXPledld71zTSFtfWw7VNJP7M9jZr4KtuP6RcRIAJEgAgQASJABIjA1UOAekIEiAARIAJEgAgQgc4EODNbZ6sLfnTixIlxEyYiBKxfEw6hRJa+slvpngSF5Srl2apSXpKrSw5U7UtuPNOtWnvZOHzpUe7o0vCuvFpp1pUbq/N3PDpv4yPbOWuaZrXPK8rwPIEjBjsv+YMsfv1l3fZrREdEVh+sXrrH1WkCwhGpr/AVcdy3zLYdVxRnaiwRIAI9JkAFiQARIAJEgAgQASJABIgAESACRIAIXN4ERowYcezoEYSAEQjmW4oEDqFEFq/pwd7aoPDz/Z7SyZK+Tw4WzYIcKSzclpO8M/9MWWtND+q+BEUudpXjB0Zc7Cqvlvqy169ESF0X6w9f+u0HzLJVHdFafbD66R70Pnv9/csGb+c+n9tRNnzpUl26Q0e/iQARIAJEgAgQASJABIgAESACROCKIkCNJQJEgAhcPQQQ/EUIGIFghIMhSOAQyvPpobVB4eGu0d8W/AjRJeyEdhBr69Z8GLP9r/Mf7QjsMcw5La/c8Wi7Dcsfm/VuUBDlOj5FiiJZ6ydo3eipoIXozLSJ9e2VnTPr8DphPfJ4dYeKNdkijZ9HH0Vt2uZ2skXWvI1M7LKIjm8j6JTb3hgzZdtzNa0w7IihFyOEKAvRmPEdYNCQ9hT0vGhytY7RKU26Pd+EJW/f431nj4bjosk1SyB726+xj9ygH5wNn3/b+OTMbJTSgcUw6dLZTKeuavrV0Udt+40UWi3moFFF7Rkad7wHYOrQ6X6bc6czoAQRIAJEgAgQASJw8QlQjUSACBABIkAEiAARIAJE4OokgBAwAsEIB0OQwOF59tPaoLC7xG3t0HchusQotxFW173j0QjNhzE1f5+f9UHyPD4IibBaxK+3tX87AP85zbmfa0w4bvsjG1da+jLiHas63Ol9wLO9NbHLVjLfwk3WB8yy+807iV2WegOsUFVs++dPzzXyW+bXjbw3SxXxFrHJA1Ebmo/iHb3ZzqxcH/E5XDPjP8jivz3CIBcRTBQ3V7Y916iFxsRMuoXn8KVHtw/W9GvHo/OY7bqP2yIH0qlTFi1h3GticlwsEjDxCeDY1CzMke2PtINd2hmyrq3Wg9IWMVGRRo+aNDME42g4G439a+zp5xIRoGqJABEgAkSACBABIkAEiAARIAJEgAgQgauHQPtH9Ix+8Yqrp5+XuifWBoWblS3faj8pjMS7ea9ADjduDXd3s6r92ZnJTMenPsOXvvIIQnvtn9B8xeCbgHfwn96d1x6TNec9YuD4je2hZSOT8R98q3Wqq8jIQqsY/8Gz2o+hzr3hESY5E2FYNLJDpynKaDdLFWkNmPG3zdd+mTGKaz8XrJmg8zZqe8gbaPemcy2XHW/UQs1nWjsRM+2W0W5zP9/OzGPnMdsRsNYqdDvDTpmzbB8MTY/M/mg/Iq3zbClhclwsEjCECO9mwrfI0Rftp4ytBsUwJirSumsHYDQbjf1rzWlHBIgAESACRIAIEAEiQASIQO8SIG9EgAgQASJwDRLQfkTP7O4aBMJ3WfetEcc6f78wn9uDvbVBYX3X8/sOhpxpiR/h76evP9909voJiGFqBj3rg/EWnYUvPar5/8DuR6zSfFRSEzG16MWKTKsq0vnR/K9ymubjxygSyzDnk6urwjhh2a2xPcNY26mOT8qiO2bFRD9NVamvMzcunTui+bKIjX+d+6YR/i3C4EhtBF7fndXpzv51xYwr4rOsn428Pe2JABEgAkSglwiQGyJABIgAESACRIAIEAEiQASIABHQJ6CLCI/Qbr0SF7Y2KOwocrg/5C4IEk1y6f6CzOKmOrlKqd8+s+nwyMFMR4BP+/+Hab4rVhuM6/QlEVmpsfwnQTWfxDTrTJeB2CaCx9pP+ep0SMT+ui0bvxiNk46PJ2uOu/pBIzu+SELTRj1zMxXpWSCJ4ozhtwxA3S7nk9vuAsHc+beN71yFCbc7Hm3/EmPtF0dw25l5psPmep3qwlJX//klLI0LY6Ijmo9rbzzX+B2PRixj2j873VVDjKeWCf86J3xFet8bnL1+PYLRFmajsX+dM0oQASJABIgAESACRIAIEAEiQASIABEgAuYIkJ4IEIHuE9CPCPOlERk+/7iwtUHhWTGL7op/AIKEmuNG+AZNDOzLt8OK/dzPNV8lzGo2zdcI8x8vRVhy++BlERol/9+4zX32A0Z7fH/q4PEWvSLyqS0WsWxwp28J0BQaPzhV8wliFnnG35ygMTD3M/fz7Y9snKfxez9z2yO8laWKeAvdXtNHvvkaF4aR2PPJ1VVhRIwx51bzMddkTQgVTDu+w1nnplOnmPUT5pm11BWxNhGrHT8NgAmGX+dseVxMdWTu55qYtsYZfjSfITf4bmTzjbIelNYHKtLNT1R1PzN/LsOAHD+cJmajsX+tH9oRASJABIgAESACRIAIGBMgDREgAkSACBABIkAErkwCiBKZlIvcm5EjRyIEjECwfr04hBJZ+spupbsICrMMCzHw+OmpGJ0gCwYQJIwEwbaOOB7CaO1fQdCh0VjDoF2rjRN3GB39/POjvBkM+ITG+twP1PrlEBvl/zs3bQKF+UytTxSCNe/EOKGfizjg53zBo/OZZEb7TQUowauM/0M7FNVWp/0CY80B/7UMeuYozNd7nrn6fpDWqwGOO5hptJoOwwCVarT41Z7Pp3SthYnGGj8oYNIS5Xog5/zCtbZOaLS/tVWbHxdtXZqGoJxW0C6tTlNOq8BOp9OOE+8WRroqjNMopJH2gib9oxAv+rntvjtUpmcj6tU4x0+7f94P7YkAEeAJ0J4IEAEiQASIABEgAkSACBABIkAEiMCVTAAxHwtyMXuGZiAEbFwjlMgy1lup6SIo7ChycBQ7WPYFA0eRo2Wb88vt+Ggry2+Gn8I9P+cmSu9Ytaz9iyw6ZV7sZnSqnA6IABEgAkSACBABIkAEiAARIAJEgAhcegLUAiJABIgAEbgaCHQRFB7iOnie32x77lIoJQAAEABJREFUkZ25vtoL7eb7zRnqOsicQW/oz30qE/FvzvSHds+/nuz1E/igMztv4yPb2z8uqu/24jRDv0ZKEwEiQASIABEgAkTgciBAbSACRIAIEAEiQASIABEgAkTgqiLQRVDYRez8ZMSju6b8HTNjt0nZNfXvJyIecRY7X/lUOr4uQBN4pq8EuPLHk3pwvgSoPBEgAkSACBABIkAEiAARIAJEgAgQASJw9ROgHl6bBLoICl+bUKjXRIAIEAEiQASIABEgAkSACBCBq5gAdY0IEAEiQASIABG4xglQUPganwDUfSJABIgAEbhWCFA/iQARIAJEgAgQASJABIgAESACRIAI8AQoKMxzuDr31CsiQASIABEgAkSACBABIkAEiAARIAJE4OonQD0kAkSACHSTAAWFuwmMzIkAESACRIAIEAEiQASIwOVAgNpABIgAESACRIAIEAEiQAR6SoCCwj0lR+WIABEgAhefANVIBIgAESACRIAIEAEiQASIABEgAkSACFz9BC54DykofMERUwVEgAgQASJABIgAESACRIAIEAEiQAS6IkD5RIAIEAEiQAQuHgEKCl881lQTESACRIAIEAEiQAQ6E6AjIkAEiAARIAJEgAgQASJABIjAJSBAQeFLAJ2qvLYJUO+JABEgAkSACBABIkAEiAARIAJEgAgQgaufAPWQCFy2BNRqtSYozNFGBIgAESACRIAIEAEiQASIABEgAudNgBwQASJABIgAESACROCKIKAJCl+2QWtqGBEgAkSACBCBy58AtZAIEAEiQASIABEgAkSACBABIkAEiMCVRYCCwj0ZLypDBIgAESACRIAIEAEiQASIABEgAkSACFz9BKiHRIAIEIHLgIBcLm9sbKzTbk1NTQqF4vwbRUHh82dIHogAESACRIAIEAEiQASuIgLUFSJABIgAESACRIAIEAEicHkQUKvVZWVlu3fv+uyzT5599pnnnnt248bP9+/fV1paiqzzaSMFhc+HHpUlAkTgaiFA/SACRIAIEAEiQASIABEgAkSACBABIkAErn4CV1IPEfbNzMz4/fff6uvrg4ND+/btExoa6uPjgzDxn3/+kZmZCYMe98dSULitOvuPj5Y+uVi7vfLOTyfST/76xbs/xta1tpWd2bn5j53lTcoeV6wryKlVGTv+9/zT2lqWLH1hw/aiJhmny2aYhtyYP3ahLllNbuynq744ktuATLVapVLrW0HXtaCuzP0bPt2brFB1lG2rOvzHli2HYv/ZsPbTXWnn9F0764lFR196gRvDqeTK7iPQtrosYfMbL7YP7LKP/8yvlWrVvbzr2RhpG8E1V2T88fFTmjmx/Nk121MUKpVCqRszrUnHjlM3xv+69o/4wh7Mhw4fZn9zamVR/I9vv6xpyJNvfxqTW69oK93748f7MurNlrGQoVYpVWoL+eayOP01snjJM8+tO5xbq7Tg6TzmhkEbVLLm2J9ff2rp4iefeOyxJzRz5pV135wtt2rCnBerjnag75n7z61ZlawpZsuar/ek8S3QnKN+33g4K2O3desX9nu3f3umjC/dUccF+A1uJ3Z9ti9TN0/acmN+3/J7jMmldkHn8AXoHLkkAkSACBABIkAEiMAVR4AaTASIABEgAkTgiiRQXl6+efPmwsIiLy8vmawtNDQsMjJSJpMGBQWVlJRs3vx9RUWFuY6pVCqO64h/MozBIUpZCgorWqqzCnNCxt94N7Yb543r4x80YtKC8ZGudoL6wtNH4k/Xtqrg4jyF41TlGYcqPUfefiequeu2WVHejjasntOWivT4M6hL7eQTPnXO5P4+9oyyNeXAT+/+eqqV6d7GMpxY3rL128N58vaIWlNl7r6jf5er3aNmzJ40JEgs1K+5e86tse7oSy9wUxYcfmXD35l1beeG15oWaG3q8o7lCoPn3aQlPnOkl6NYq+7VXU/HiGE4WX36Dx+tPyoYiwlxyw0zPOprWqtTNmz6KSa31hgcp27Nidt1NKe+Bxy66DAny4n56b3fToWMu+Huu2+f1j9AXVPd2lZ99uA/Z0q7H1Xk1LVn/nx508FqS9Fc0y3qtEbuumP2QOmnq9/8/mix6TA5w5zP3DBoASuShI+aj7U5KbC21kkzZ26aPSnY1ZoJwyl6zEqvESzWrLThn29j8zXcOHlT7qFvv/r1931FLTBSN1ZkpBw/pRT5DrRu/eKcdvbkgcL6XvjmHVRvQVTy5tyT/5wt080TRUV63PG49Ca5iUIXcA6bqI1URODaIUA9JQJEgAgQASJABIgAESACRIAIXMEEFApFUlISwsFTp07Lzc09cODg8ePHYmJi9u8/kJqaOmrUKC8v78TEE3K5iVhDS0vLli2/5uXl8XHhhoaG3bt3nz59Sh+HpaAw7CTOngOiR43FNiI61N3B1kFkKxEZfD4VcZbMs8ePH487fba4tUcfXWVFYu/wYWPHjhk7Zszw/gF8SFham3868fjxxNM5VXzsVyAQ2jg6sAJW0Fx8OjE+Ni4+Pi6toEVuHCdEw82IQOA5ePzw5v3HMjQhJYaRV+SeqasKGDUwzNFO7Shm+QB6c+nZxITjx48nFVQ0IaheW5pe2qDhy8lqclLTqls1AeXmsuSCmhbe3kxlltRKaUNRblZpcQ76mHDqTEm91n9z6SltxWkFFeiWSt5SlBGPdsTF59TjmFE1ledkllQUpJ4+czop6XRs4omExKQzHXwsVWeQx7Ksa1D/MWPGYGBH9wtykAg5pbQ8VzuKcXE5lXy/lDV5Z7OLS3LOnMoqqazI4dNoz+mi+ramqnzgP346q16q1ERjVdLynFQNs8TT2drx6vkYcVxrZVbGKcWkWYvQvCmTr7tlzsD6rPhjx+Pj4uKScksKCzIq+NAap2woLystb+yYAZpedho7KFTy6qIMDcO4+OJ6uaapUFopisbcU+m2TiOmTps2duzEG66fO25osEhblp/zaE8HK8awXobhbY4fj+PXhbQm90RC/BFM2zPp7e3XurJyd26NjBs/845HFk8JSf17S2qdpuvShpKz8XHHjx+Pz6mUq9SoNz1Jb24om3LPnMKwHU9K60G9AqHEu+9oDMTQcC/fMM2cGT6wr4Oi6swp7WgnZ9Z2vBlSSRtyUk+iGbr5rN81rrnT3NbP6iLNClxCB4c1JmeXyxmOa8w5kVQb5GqbUlwtZ1TSqtycMtmQIG8Hu/b1y6+RurKck/FxmJ4lUu30BBPNOSou7mxxg+4UZTzncc7JLq/X/LmAdj7nVbao1JpxLCxt99NFU63Obm/P8fa5oVdOrV3j7e0/3t3zm54jShIBIkAEiAARIAJEgAgQASJABK5iAtQ1InAtEJBKpTk52dOnT582bdqCBQv79OnzxBOLly5dFhYWtmjRouuumz116pTs7GyYGdOwsZF4enrt3LkdHhoaGvbt21tWVhoUFKRv2UVQWN+UYVpP/vLOui1Hm2SaqCifJW+qOPDPR598uWnz9z99snbTv2dKeuUzeK0V6T9vfOfzb77c/PPPf8QkFdaiNlVN7uHP1r53LK+xKO3ogeNJ2Qm7fz94uptxLoGdW/+ho8QxMcmINKulrdnJpxoip4W71+359MVP9+dqQsBZBzZ8+fFX3373zcefrftme0ZZ8bG/1206kKfgVDWnf132xPKtaS1qZdPR7179Ia7U3Ec10VyLounL2uceWfX5pt9+/m7DeyvW/pZQ11C87aMP3/n4683ffPzT3sSKRvnZQ9+v//yjH3748dv1H3wfk96ibkn8eeUzT7/+w+Yftm/9e2fMkcykY//8s+NEUaPFurrOVCvlKQc3f/jJp9/88MMPP2/c8NGvZ0rQx+rdG55+5q1Pf/7p99gzZ/5az6e//+ydl157a+WnX3y96fuN77701td7M9oUnKIqY/tv33/3/ebPPl3zydc7ypsUPR8jlpW4BQc7FR89eLRQ84lOgYhpPhm7LyM58fC+3duPHP/uk9U/HinANFM1lfz7/dd/HyvSBNS1vaztPHY59S01Wce+WLPu429++OXHT/YA4bmZqy1geSdxCu7j0ZZ3eO/pEvRRKBJLbMQsw8gbq5P2/fDzL5u/+3jla5/tLm5RGdbbIJUZrYuK/PjY48fLUg9v2RGTU91muWbLuaytR9SESV5uWelFjZyiJffIbxu/3Lz5x8/efX31yfym5or0mKPn5kZz9pGff/rp281fr1u7+odtp1oAzrL3rnKxNv/8bsOm77/b/MPXn320/vt/TjRIVTgPHP37sw2bvvz+h81fbly38Ztd2rFr98W1dprbVfwbmfbMrn6xrL3/4OgBlSfSqzi1qjAjTjD7+nAHVWpemVIhLy7PUQwa5i+p7li/rYk/v/3ss0//8PNX329c99JbG/Zm1LY0VBz4be26jz/+/tc/ftlzJLlEMwlMzvnapF/+9+3OcjBqyPh8xRNv/3KiWa4sSfjlq1//KGrQxN+7aqtV+WBlcM7UTWCcY8+1/4dvPvhw3Se7k5tlvVa1Ve0jIyJABIgAESAClysBahcRIAJEgAgQASJABK4pAkqlMiMj48yZszt37jx48EB+ft6pUycTE09UVlYmJCQUFRXBoLCwUKUy8S21IpF44sRJkZH9tm/f/sMPm6uqqubPX+Dh4akPsIugcGPuyY1vP7t48eJX3ll3olSpVquUKr0IBacoTTq6J1Z489Nr1rz/2kPz7OK/P3DuD6b167GYVslaY39ctWzpkiVLl23YfrapuS5p5x/xtYMff3X9hndevX2YT0dpTqVUcgLRgBn/fezuBWNuXvruY9f38bDryLXqt8jWcUj0aEHCgZx6Ttqcm5EknTJvhBvLcCqFUs0xbWV7vtslC79j5ftr16x5yD8/MSGl3ss7vPhIfGmbqjj5mMLVJSk5p60p+1RyWP8wL0EX/Cw0iattbrYfeOMLb659/ZFZ8rPbMgpzYg4z977w1gcffvj49WNtKmP//Tll2P+9t2b1e88uHZn6zY6sBhXwV6g9Zz755vOvvPbsQw8Mm3HHS688d/twXwvVmMzi1OrMnZteenYpRvbjP2OKs4789u3B4Otf3LDhw1UrXhqpOPH9gSwpop9SWb0g4N5X3rx31mAHtdzWrd99r6xfveKmlpi4mqDrP1j/4Ypb/Q+fSm+WKRlb35n3PfnW6lXvLL3FtWTn2UrVgJ6PEWvv2u/mZfeKz/746pLF3xzMlDuE3HjPksmzbnh4+Qsv3jlluLdr8YnTNVJ1Q2VeaWtNyKDQ9hlgNHbHEvMLM1LKW0a8vu6D9955e3q4czfHy7bv5Ftuus53/4evvvXOqthCKf/BcKmKk3tGP/rihytffcI55beDyRkGc+ZYYkHeKcN1wQ66/b/339Z/xgPvPP/w+DAXk+NivVIktlcrRCVVtQpG5Dtg5vOrV69+9527/JP3pFU5hU548P/OzQ2ha/+7lj+/es3a126KLM88VtqotL4WE5bKBqzNA554NdkAABAASURBVAU+j7zw3oYNH638v4kpRw+eKqktTjqwZWf5nMfe/nDD+jUvPSTOP7wjqUxXk6pRf26Pd7M14di8irWx9YzsE5J1IqNOVZ52nJs8buxo/77NGfnVTRVFWTlDBofb6dYvg7ixokxhP/yO9z7csOpW/5KTKVm5Jw9sPdR2/fINH77/5rOzwlhWwHBca5GJOe/UN1p06nRaVWttcTZjx6Sk5Fc3V+VntTra9HV14j8jbr6ZRjnS6qK/P3oFS0wrz639aW8pbNSWz5mcWtXR/g83vH9j0J5vd2Y1Srv3CXfUchUJdYUIEAEiQASIABEgAkSACBABIkAEiMC1SYDjuLa2NqlU88lCkUgkkUigYVlWoZAjHJxSJctqZBQKBR+tMkZkY2MTHR1dX18XE3N42LBhXl5eKKtv1kVQ09YzeNL82+6+++4b583s424UFlFKq3Jjt+3d+b8l/3fHPQ+88cX2/Jr06iZ9/1alWaE4fPTMO+68++677poVFeTINWVmNzj3GR7kZc+KHYLD+gS76/nRBEg0PwzD7/WyrEkKbX37D/NwTj2RUV6XHnvSccr0Ae5gyhflGouPpyTt+nrVA3ffec+jr22LO5RT3ewaFBbEJRWV5R5P6HPTgumeyVnlJZlpkeOjA+y7wMc7NbP3COo/cnB/Jzuxo2+Ai7qiRuU9qF/Jj6tf/vpApb29PVd+6o/DCd++9vjtd9y19I3vsosTimrUrEAQMWJYuKuEhc8e9R7lNMKy3oMmXX+L5juFZ46IFJSlnWyIGjfCX8ywNg6+0aMHcEn59RwnsrXtP2a0ny0LPkIbm4CoKF9b1sUvPNRz4swp4XYCB98wX5lIpVar1CLbmtNb3lh816PPfrC7sFUmU3SMTk9ayYrtgkbf9sxzLz5xff+937313NeHWhSaT3dqWi52GzwqvK4pubCsKjf1ZLHT5FGh9ho96jMeu8pGx8AgcdWPb77zeWKhyMdNoOHGW1u3F7sGT795yevPPTzYIf+5l1f8erIc5RxcPIePGu/jwNp4+Ee61FQXZBvOmZKy0kyjddHxeW7AhJOeiW6dq9VKRoTxsRGJWKm0cev7d9959+OfHMwoqmnV2JyjjqGxz97+3uP/d8/Ta36IL5cqlHovdbrTiHaXbQ3n1iYj9uk3uI9MVV1RVZaXXeUwanBfVyEjdPDqO9DfsyWvXHPS0lTBsS6h5+a2g4OdRKO1/oeV2AZHhrml70s7cXIvO2TEkJA+QWI0pDI3Lbtk7MQheuuXY7BGIkdOi8astXcL8xFWlRaVZmW0t01o4xI4cEgA5oq6tdDEnG/y6jcpMDejuCz9bJN//+unNZaXV1blcUKn/oPcu9lmnJwkzp7R027AyVMrt84eN1hzGlOZOmc2cjwNjN259jNivwFD+zUrm1Sq9mzeiPZEgAgQASJABIgAESACRODqIEC9IAJEgAgQAYsEWJZ1dHQIDQ2dPXv2hAkTfHx8hw0bPmLEiODgkIkTJyldA1WugUFBQTAz6aaxseHIkSO+vr533nlXXFxcXl6uQUhKgGJQmRFG7OTZP2rkmDFjhkcNdrNBaALCaI1RDrEVJJ0GjrvrzQ2ffPLJp19888unq58e5AZlNwTuEBT2Co8eM2b06NGj+vm7QKN2sXdwsRVp3KhVCoUSMUZGU7WmSmRrktofjUF3f1gXr76RLl7pCQkxB+KDJg7z04VYEZLhOIGo741PvPbBJ9i++HnbX08tGh4S2t/WS5S4f3vSkDFjon0d7E7s2x3vH+rsJhZ2t260nQeHvUQoEAk18VakEeBXS/xvfeP9528fm7zm1de+3FXcIvILv+651Rqyn3+x+fuf1k8PEcPSXiJurxRAOPhrP+rWL4ZhXYL6jx49BltkoIfIVizyc7XnnQGxRjR4WZZxkIg0R+0/UEIYhpFo1do0KlbVH//lg3e2qW5etnrNG8tmDRJr2wUzjQHyeyKM0M0/fNSiR1Y8PIPbtT+p43+Yw/gERE8Z6eJeVpyVeuJU/1Gj3MUAgfZp6jQeu77D5rz6xYaFkoIvXnjh2/gSpbrbbWHELn2Gj7/j0af/21edciipSsYJBSyA8Y7QSWAzrHfBYEeR0brQhC7RSL4EX9raParQzE1NR/kiyuqi1IpyJtzfuTl319srNreMee7jjz5cfEOEqx2Yt9tqTOXFv65+66eS6GdXfvjuM3dHBaB2jboHP6hc45rh9NYmKmIY7Dg1Yyu283LUvLHSumbAWVsVdhCBbeC5uf3VrtJmpdbK6h1r4xk2xD+4PPZwjKJvcIiDY3BERElN5fGEmPywwQHaD4qjbZqWoDKG0V8jMplcv20qlUIu03RFLTYx5wUSvyFjw2Ni4pMUTXajp4/rl3zwREZ9VVFIoIfA6sa2GzKcQGwXMnAElphWRg4M8bFBHshwxnMDTdKS7Nx+HHEOEiHWIQqSEAEiQASuDgLUCyJABIgAESACRIAIEAEiQASsIyCRSCIiIo8cidm7d8+///6bm5vz0Ucffvnll62trfHxcXKlkmPYiRMn2tnZGfuTy+UHDhyora1dtOj6mTNn9evXb9euXcXFxfqWmqAwQg89E04o8enTx1edU9lq6+Xr4+IgkTbKWGH3nHHG5nbOfZxUeWdOVTQoVG1VyadP5pRrAj6IPp2zlSsVDW2aWPE5ldUpR8+xo4Pqj3/94xH/8VHBIn0GLoFj+6kKsyrEzh6+vh5Mq0LNqcVOHmH24mN/xoSFBwcHDfLxaN0Vo4iOCLOX6Je0qnZNZxEY1IquQHu/GvJzW5wGTLnvpZXXV1acqbHtM9S5ILdcjXZ4eTrKGhWsQFNaVwphJK62WdoLHyJkbX3692s4cvBUKXgqpWUZKTkOoyKdz9VkOnWuNdKW4jr1oJFjh0QGS5QNhTXq9gI9HCNO0ZR/MqNKreYYoY2dUC2xtbOTsExDa6sc050ROIWMD2lNPPDP4fQBYwZ6nRsD47FTyRsr86pFA256fsX9C9gdidkqtbq9bdb8UrUVFuYWVrTCVi20tXO0c3CwFZ6rD2qtuAQZzhmhyLuv0bpAQY5T1bdI28dbW9a63TnUsOe4+rR9f/592in6luHBdm01VVVOA66bGO1j25JdrpDyX9mACcbPjYbqnFbXiZPH9/V3kTU3VDVr1hF89Fxs3fp7ikpOxubXSjlGXpF+ttzd0dfXy9/X3z7/0MncehWjbqrIzalr9IwMbP+WCEQ79ed2WVJxdbe+VFjTWDtnX1eh/LcfDkSGBDraiB19Q4KKsn/8La7/+EHunb4TpBMqTUmh2MPDjc05llLSyqlkRWmxmAUMw5qc8y6s0DdysPTw/oJyeWR4/8GThpw9GFfPRvUPcGC6vxk1RetCZOKcKTh3zsTIcVVnkwobZBzTmnPshCy6r5+9TXc/4a6tiXZEgAgQASJABIgAESACRIAIEAEiQAQuJgGqq5cJ2Nvbz5s3r7S0dPv2bWFhYdOnz5g4ceLTTz8z8/6nAvtHsaxAKBSGDhqeUqNECM2gbgSFEVOeP3+Bt7cPosaTJ0+Jiopua9PEuHSWiFTp0kYJloV3vXgEahPzIVRkiBAeE9j4DZs5c6Tq17cWL1my+NX3PjhRgriikZ+uFJxSEf/T6qeWLl2yZOnzL/2Y1iQaMmfeUMmp1S8ufv6tD2NLVE7OmnayAk1vNe0Rir0C/IVxn77w8Z8ITnXl3jjftu/oiV7y8oaI/oN9278CQiiSCAUsY+s37d5Fntk/vPH8siVLlnz899HaVo6x9YgKd2tsVHk7Ozi4u/mJhU0qh2Bfb7GmUcbOLWlYTQ80xViBJqXpC8PwaVVT9pZVrz+7dOlLPyREDhw9aMiYm24LPf7Rs0uWLH7qmRe3n6lWw1DYzp9hGIF3xBhB3Mfr1v58QvNVpdBYL6xQfK7xrMAxYNgddw9O/v451LXsuRVpgmH3zhxgxzDtTLR+9dICsUTIapWMQAhqjK3nqMHBVYc/Xb78mQ93JasYbW7Px4hrbcz+/uWXnlq6ZPGSpa/9UNDvvkX9QoJHupb/tWHlh7vSFCqbviP6VsQmiGfM6ueqCae1t8147JraKpP+efep5UuXP/t5bvBNI8PEnQKIfB8s7KV5sX//b4l2e35NjCxwypyhziJWKBJjpmiLadN2foZzRioxsS5Y1ta/f2jxHytWbzqa26At3o2dbo0sXrrkuV/O2A667tG7xrgJhY6BIydIjr/9/NNLP/67rFlpI9KMzLm5kWU7d4hk3xdvPfXaez8nlouEmrnXjVr1TFmhds6InIbOuWmCd9r6V59csmTpuz/HjZ5+3dBA74BhcxZOtvln3WJModc+/N52wKzZUX4ihhVqWaka9ef2yBB3XbhYrwKLSZGTd3RkmFAUEObvaSNiGNe+00YL5DWhw/u3f693+xxgWIFQt0a0abGN37AZM4crf1m5ZNnTz/+RWOXgJmbNzHlbVuAQMGycQ3puU1CQu9AtbIBj6klV+Gh/LAaLzTOZKRTq5okmXyAUibAyzJwzO9qPqD2nUNRs/3wF5v/7+2qvv250kL1YU55+iAARIAJEgAgQASJwORKgNhEBIkAEiAARIAIXkEBgYNCDDz7k4uJ6+vTppqamrKzszOzssmbF0XqHimZFeZPihzN16VUd39+p1xAHB4c5c+Z6e3uzrCZSZGNjM378+IiISD0TxlKQyMF30C33vjgxzL6jgF3Uzc8/c9tkN3u7kLF3Ln/03j4eErGDz3V3Pbt82ZP33X3vnbfeOmVkUHcDGAKBKOqW99577ol77rn77rvvuu3W8UGuDm7BI//z8NKHH/i/22+97aElb731OOqydQ+d8PDylzTtEdoEj7351XdeemjmKC/H7lao6Y3Ya8h/V36x6cUbArXFWaH79P++99+ZkSIB6x4+/bFnXvq/e+67++7/3HPrzGB3O5YRh0y8a+1X626IDhALnYfftOyjdUuiA5w0UDXOuvHjMXD+I3d27gsj4Ps1ZczUu++/++577374wceeWDTN39N92LxlLz7/1H/uvufeex9YNDvKQWDfwV+IKoUeAx9+7eXHb1k0ro/mq0qhsV6CJz/55CKMo8YPSgltHAdf99hTS5ahrvsfWP7A4nsi3Fl9JvppofvQh9+9Z5iPI6aO+9Cb3r1nuo+Lc5/JNy5Zvuzh++697/+Wv/3Sy+c3RgJHr5FPPvfwXfdgu/fx/z7y0OyBdg4BNzyx7LnHH5w1JEiMVovtbe3GXz8z0l7QqZ2GY+fjETT69icevfOee+5d/sgT94wO1i4E9Ng6wVhPu+nR5Q/ffffd9917z5MP3D4y2M3Bqc/Ny965bbgnw7C2HWnDet3tJMbrghU4h45/5f2XH1swvZ+Pbk0x1mz6a+Seu+997D//eeiOaf52mICsnU//+156cdn/3X3vbXc++/onj83QzOFzc6Nfn5G3PvDskkfvu+3Wxxa/pl1HEmtqNLYZTruQAAAQAElEQVTRzRl7n/433f/0Ew8+fM/d/3nwsWWLpvV3kjBiB8+pNy9Z/OiT99193z33PX7X7VN97M/xEfqM0Z/bPihgXIFljdBhyLzHvvhRuwbRb8Z++F0vbvzxremhzpiHevNTf43w56spfn7h19+39In/Pnz3Pffd9dBLK1/UnENMznkGY+rS54E1n73z5BwvscDRf+JLn37wxJyIHpxiRPbuU+9869ZhmCeMdnMYOP/Rx5+4wc8BrAzPmRLhufMPKxD4DBmzYP6Nd9718LLnls8Y5i9CD7UuaEcELhsC1BAiQASIABEgAkSACBABIkAEiAARuBgERCLRsGHDHn30UU9Pz6yszIyM9O+++dq+Ks1eoNqX27g/r9HLUTSvn5tAEyrpdnvMxhs4jjuTkllUUp2edCJOu+Xk5Lv4h4f5urAMa+cWEBbkaytiGUaTHjx8DLYRUUO6/xFAJr+gMKOkVfen1kp5RV5yslrNugREDhs1ZtSwocH+AcF+qEsgsnUN6dPXxRZBQRbp8Kgxo/sFOkhwyFi/nT17VtObE2eKa5tqi9LjNQdxlZV1nqEDwjxsGIZhWYl336HoDqRfoCfvXuLk0y+ij4utiGGETj4hEX3QHpbp5tbS0nI6raCssODMyRNqgb1+X5B2dXbvO3QYKh0zJNLTAWGo9j5CM2rEMH9HVCfs4K+puL2dw6NCuw/d3rNPqDfGUeMHP2By4lRyeSOSjFopL0rRUNFjomHiqeMjcQnpj+agPYzExb+/P+LHjNDOLRKTYNSIqFAf/8DzHSOhxLUv/4XHY0YP7+9vo6lKqJkPw0f0cWHj4w//sPHrBFuVLP8MGmrQzs5jJ7B1DYwCwTGjh4V6di8izDAtLdK0ggopo93U8uqCVKyENjnjHzHE1wkzgRGIHfh0+1hoKhrTMWdMrAvYBw4a3TG+WrfW7TqvEU5ekROPnmunbmub3DVwEGoe3T/YL3hgmLveHB6umRsSl4ChWEgjoiJDQrTrSEPTumo1VjgPnDp1ClWdzamqyEtPPntWrVbbe/WNGoE60ZVQzVTVGDJYI/21rHXnAfS3nY/EpfPc1haweof5GRcXfyazuKmhKj0pEY2BnM2tbm6tSNGC0JsDQr01oku3j8XokcMj/Nw65icjlDiEDND0omN9aRokEEq8w6L7+jrhtIJ5GBbdPtaavO78pKRmZJe2FqS2tzYu7kRqfnlZSc7pxHi5XGHnFoDlgrp5Vpg/nh3ri2EYodghEPNkzJghPTrPwAMJESACRIAIEAEiQASIABEgAkSgZwSoFBEgApcbAZFIHBbW595773vzzbc++ODDt95auWDGlNuifG4a6H7rIPdF/dxcNZHSnrTabFC4vr7+t99++0FvO3HiRE9q6KrMsWPH9CrRJPfs2YNQVFflepKvUCj27t2rqaPzT05OTk/cdbNMVVXVTz/9hJq3bdsml8u7WfpCmV9aJt3tlZbhn8ktPkNdG/f+9StgXrix09alGS/Uwssvv/xSUVHR3Tafv73xGrlo7TE4D1y4tWmOkrn5yRPg9xduDphrlWW9hTZ3tfbFfkOmTR0SZCdmLVdBuUSACBABIkAEepEAuSICRIAIEAEiQASIABG4zAnY2tq6urq5azc7OztXW9H/Dfe6a6iHm53mY4tMjzazQWE3N7d33nnnQ73t9ttv71EVXRS688479SrRJJcvXy4UCrso1qNssVj81FNPaero/DN+/Pge+eteodDQ0HXr1qHmN954w9HRsXuFL5j1pWXS3W5pGX6w4aOPP/3kY5CEXLix09alGS/UwsvatWv79OnT3Tafv73xGrlo7TE4D1y4tWmOkrn5yRPg9xduDphrlWW9hTZ3tfZt+824/84Z0XZis2dmy1Vbn0uWRIAIEAEiQASIABEgAkSACBABIkAEiMCVS0DAMkL8MF1t5vMp9GCeDeUQASJABIgAESACRIAIEAEiQASIABG4sghQa4kAESACRIAIWEGAgsJWQCITIkAEiAARIAJEgAhczgSobUSACBABIkAEiAARIAJEgAgQge4QoKBwd2iRLRG4fAhQS4gAESACRIAIEAEiQASIABEgAkSACBCBq58A9ZAIXBACFBS+IFjJKREgAkSACBABIkAEiEB3Cag5prdExTFKtVnhutsysicCF5sA1UcEiAARIAJEgAgQgQtLQBMU5mgjAkSACBABIkAELjEBqp4IXOsE1GruSAmzI6935PdMZtUJ1qT8L549Uc5c67ip/0SACBABIkAEiAARIALXNgFNUPjChp3Ju1kClEEEiAARIAJEgAgQASLQToBjmCY54yzh3G17QRzFnIDhvOzUxqJmOFTUXiv9IgJEgAgQASJwUQhQJUSACBCBy40ABYUvtxGh9hABIkAEiAARIAJE4NolIBIw4t4Q+IHYCBljgX/momxUCREgAkSACBABIkAEiAARuGwJUFD4sh0aahgRIAJXHgFqMREgAkSACPQuARXHqTmud32SNyJABIgAESACRIAIEAEicL4ErvzyFBS+8seQenAlE1AqlfX19U1NTSqV6kruB7XdEgG5XM71UkQD80TWnQ1Vq9VqS40zk4cGo2x3qpKhbWacdVutUCi6VTVvjFLdrokKEAEi0NsE6loV5Y0yC1JV31Srt1lYuXIV1yJX7cmu3ZlZ0yRTKdUUGu7t0SJ/RIAIdJcA2RMBIkAEiAARuIoIWAoKy1Ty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EQEiQASIABEgAkSACFgmoAkKc7QRASJABIgAEbjCCVDziQARIAJEgAgQASJABIgAESACRIAIEAErCbQHhdVX4EZNJgJEgAgQASJABIgAESACRIAIEAEiQASufgLUQyJABIgAEehtApqgcFZWViptRIAIEAEiQASIABEgAkTg8iFALSECRIAIEAEiQASIABEgAtcMgTNnziQnJ1/M7mqCwmFhYZG0EQEiQAQuOQFqABEgAkSACBABIkAEiAARIAJEgAgQASJw9ROgHhoScNRuhtoLeawJCovFYolEgn1+fn4abVcIgfT0dJVKhYEjIQJEgAgQASJABIgAESACRIAIXPYEqIFEgAgQASJABIiAWQIikUggEJjNvgAZmqAw/1/RqdXq06dPI21H20Un0NLSktGdDRHhY8eO1dXVYbyuYikqKjpDGxEgAkSACFzBBKjpRIAIEAEiQASIABEgAkSACBCBq5NAcnKyQqG4cuNy54LC6AOCzsOHDx9F20Un0L9//0GDBk20ehsyZIitrS2G7PKT3mxRbW2tj48P4JAQASJABIgAESACRIAIEAEiQASIABEgApcVAWoMEbiWCfTr16+5uVmlUvVmIOzi+uoUFL64VVNtnQjY2Ng4WL0hfN+p8FV6wLKsm5ubF21EgAgQASJABIgAESAClwcBagURIAJEgAgQASJABIgACHh6eopEois6IEdB4St6+KjxRIAIEIELToAqIAJEgAgQASJABIgAESACRIAIEAEiQASuMgImgsJXWQ+v+u5wHNdlH2GRX6/4JbXhi9N1GTWyLu0rKyt//vmnTz756NNPP+Hlk08+hnz88UepqSldFicDIkAEiAARIAJEgAgQASJABIgAEbgCCFATiQARIAJE4FolQEHhK37km5ubGxsbLXejtk21LafJUSwoblQeLGy1bIxcOzvbqqoqJCZOnDht2vQpU6ZMmDAhKiqqvr6+qKgIehIiQASIABEgAkTgSiVA7SYCRIAIEAEiQASIABEgAkTgmidgIijc0tJy9uzZ43ob4oBKpbKioiIhISEuLq64uNiaT6de82wvEgCFQoHRsVxZTp28okUV7m4zNsBuuG/X/0Odk5Pz9OkzZDK5u7t7v379Bg4cNHRo1Lhx4xEgdnFxueSjjwYUFhbqh8Lb2tpSUlIwZ9PT0+VyOWhAc/r06fj4+JycHJ4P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CiiggAIKNAmBmoPCLVq06N27d2ZmZlAfgsL5+fl5eXlZWVmhUIi4cCQSKSkpCb71XYHmJmB9FVBAAQUUUEABBRRQQAEFFFAg9QWsoQKpJVBzULhyfYkLEw6OHi8uLjYoHNVwRwEFFFBAAQUUUEABBVJEwGoooIACCiiggAIpKlCXoHB2dnZRURGh4cAkNzc3Jycn2PddAQUUUECBpi1g6RVQQAEFFFBAAQUUUEABBRRIdYFaB4UzMjLat2+/cePG/Px84sIrV65s0aJF69atmzCURVdAAQUUUEABBRRQQAEFFFBAgdQXsIYKKKCAAlsFah0UTk9P79GjRyQSef311ydOnPj555/vt99+xIW35ucfCiiggAIKKKCAAgokkYBFUUABBRRQQAEFFFBAgYoC8QaF27Vrt9deewXB3648HSBUAAAQAElEQVRdu5500knLli0bP378wIEDhwwZEvtPDFe8gp8VUECBxhbwegoooIACCiiggAIKKKCAAgookPoC1rDOAnEFhYn5EggePXp0mzZtgiv17dv3iiuuuP766w899NCMjIzgoO8KKKCAAgoooIACCiiggAIKNKiAmSuggAIKKKBA/QXiCgrX/zLmoIACCiiggAIK1FnAExVQQAEFFFBAAQUUUEABBRIoYFA4gZhmlUgB81JAAQUUUEABBRRQQAEFFFBAgdQXsIYKKLAzBAwK7wx1r6mAAgoooIACCiigQHMWsO4KKKCAAgoooIACO1XAoPBO5ffiCiigQPMRsKYKKKCAAgoooIACCiiggAIKKJAcAg0ZFE6OGloKBRRQQAEFFFBAAQUUUEABBRRoSAHzVkABBRRoYgIGhZtYg1lcBRRQQAEFFFAgOQQshQIKKKCAAgoooIACCjRVAYPCTbXlLLcCO0PAayqggAIKKKCAAgoooIACCiigQOoLWMOUFzAonPJNbAUVUEABBRRQQAEFFFBAgZoFTKGAAgoooIACzUfAoHDzaWtrqoACCiigQEUBPyuggAIKKKCAAgoooIACCjRDAYPCza7RrbACCiiggAIKKKCAAgoooIACCqS+gDVUQAEFdixgUHjHNn6jgAIKKKCAAgoooEDTErC0CiiggAIKKKCAAgrEIWBQOA4kkyiggALJLGDZFFBAAQUUUEABBRRQQAEFFFAg9QUSWcOyoHAkEilqsFdxcTH5817jRhFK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S4hwJvlWFhTevHnz559/PrNhXrNnz964ceO8efPm1vRatmwZQeHCDmteGTfm2bcOc1NAAQUUUEABBRRQQIGmLOCSXgEFFFBAAQUUaI4C79z93XB2URMICrdo0aJ///4DGubVt2/f1q1b9+7du09Nr06dOoVCodLsohUHvL/8wPfcFFBAAQWaoICztwIKKKCAAgoooIACCiiggALNWmDNkBlJHhGmeGV/U5g/suv+quHMrKws8ue9xi0nJycjI4PEbgoooIACCiiggAIKKKCAAgookGwClkcBBRRQIGUEtgaFU6Y+VkQBBRRQQAEFFFAggQJmpYACCiiggAIKKKCAAqknYFA49drUGilQXwHPV0ABBRRQQAEFFFBAAQUUUECB1Bewhs1YwKBwM258q66AAgoooIACCiiggALNTcD6KqCAAgoooIACaWkGhe0FCiiggAIKpLqA9VNAAQUUUEABBRRQQAEFFFAgRsCgcAxGKu1aFwUUUEABBRRQQAEFFFBAAQUUSH0Ba6iAAgrURcCgcF3UPEcBBRRQQAEFFFBAgZ0n4JUVUEABBRRQQAEFFKiXgEHhevF5sgIKKNBYAl5HAQUUUEABBRRQQAEFFFBAAQVSX6BxamhQuHGcvYoCCiiggAIKKKCAAgoooIACVQt4VAEFFFBAgUYWMCjcyOBeTgEFFFBAAQUUKBPwPwUUUEABBRRQQAEFFFBgZwkYFN5Z8l63OQpYZwUUUEABBRRQQAEFFFBAAQUUSH0Ba6hA0gsYFE76JrKACiiggAIKKKCAAgookPwCllABBRRQQAEFFGg6AgaFm05bWVIFFFBAgWQTsDwKKKCAAgoooIACCiiggAIKNEGBeIPCkUgkHA5HK1haWlpc/oo9GP02lXesmwIKKKCAAgoooIACCiiggAIKpL6ANVRAAQVSWSCuoPDmzZunT58+bty41atXg1FQUPDKK69cc801V1555eOPP15YWMhBNwUUUEABBRRQQAEFmriAxVdAAQUUUEABBRRQoFkI1BwUJiL8xBNP/N///d/kyZNLSkoikci6detat2597bXXfu9731uxYsWUKVM42Cy0rKQCCqSggFVSQAEFFFBAAQUUUEABBRRQQIHUF7CGsQI1B4U3btzYrl27Sy+9tE+fPpwZCoV69OgxcuTIbt269e3bt3///vPnzy8tLeUrNwUUUEAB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`

<details><summary>2 previous messages</summary>

> I’ll trace chr2:168,510,313 through the raw calls, repair log, and selected boundary to see whether UNKNOWN caused the transition or just overlaps it in the graphic.
>
> <details><summary>Ran 5 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; import bisect; p=read_metadata('local-output/preset-comparison/improved-physical-250kb/local_siblings_reference.xlsx'); d=p['chromosomes']['2']; bp=168510313; print('candidates',[c for c in d['candidates'] if abs(c['boundary_bp']-bp)<500000]);
> for t in d['tracks'].values():
>  rows=t['raw_states']; i=bisect.bisect_left([r[0] for r in rows],bp); print('PAIR',t['label'],'row',t['row'],'raw',rows[i-5:i+6]); print('repairs',[r for r in t['repair_log'] if abs(r['bp']-bp)<50000]); print('segments',[(s['type'],s['start'],s['end'],s['snps'],s['reported']) for s in t['segments'] if s['start']<bp+100000 and s['end']>bp-100000 and (s['reported'] or s['snps']>10)]); print('display states',[s for s in t['states'] if s[0]<=bp+10000 and s[1]>=bp-10000])
> "`
> - Ran `Get-Content visual_phaser/render.py -TotalCount 145; .\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; import bisect; from visual_phaser.genetics import scan; import numpy as np,pandas as pd; p=read_metadata('local-output/preset-comparison/improved-physical-250kb/local_siblings_reference.xlsx'); d=p['chromosomes']['2']; bp=168510313
> for t in d['tracks'].values():
>  rows=t['raw_states']; print(t['label'],'grey +/-100kb',[r for r in rows if abs(r[0]-bp)<100000 and r[1]=='grey']);
>  for r in rows:
>   if abs(r[0]-bp)<15000 and r[1]=='grey': print('grey neighbors',rows[max(0,bisect.bisect_left([x[0] for x in rows],r[0])-1):bisect.bisect_left([x[0] for x in rows],r[0])+2])
> print('geometry',d.get('geometry')); print('width',d.get('track_width_pt'))
> "`
> - Ran `rg -n 'read_csv|map_table' visual_phaser/runner.py; Get-Content min_map.txt -TotalCount 3; rg -n '168518957|168510313|168508639' C:\temp\Visual-phaser -g '*.txt'`
> - Ran `rg -n 'column_points|points =|geometry|column_width' visual_phaser/workbook.py | Select-Object -First 18; .\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from visual_phaser.genetics import scan; import pandas as pd; p=read_metadata('local-output/preset-comparison/improved-physical-250kb/local_siblings_reference.xlsx'); t=next(t for t in p['chromosomes']['2']['tracks'].values() if t['pair']==['Diane','Ray']); f=pd.DataFrame(t['raw_states'],columns=['position','match']); fix={r['bp']:r['after'] for r in t['repair_log']}; f['match']=[fix.get(bp,s) for bp,s in zip(f.position,f.match)]; m=pd.read_csv('min_map.txt',sep='\t'); m=m[m.Chromosome==2]; args=(2,7,1,200,75,1000,m.Position.to_numpy(),m.cM.to_numpy()); a=scan(f,*args); b=scan(f[f.match!='grey'].reset_index(drop=True),*args); assert a[2]==b[2]; print('Removing all UNKNOWN rows gives identical segment evidence'); print(a[1][(a[1]['Start Mb']>168000000)&(a[1]['Start Mb']<169000000)].to_string(index=False))"`
> - Ran `.\.venv\Scripts\python.exe -c "from visual_phaser.project import read_metadata; from visual_phaser.render import image_geometry; from visual_phaser.coordinates import piecewise_x; p=read_metadata('local-output/preset-comparison/improved-physical-250kb/local_siblings_reference.xlsx'); d=p['chromosomes']['2']; width,points=image_geometry(d['boundaries'],d['offline_column_points']); print('raster width',width); print([(bp,round(piecewise_x(bp,d['boundaries'],points),4),int(piecewise_x(bp,d['boundaries'],points))) for bp in [168510313,168518206,168518957,168530575]])"`
>
> </details>
</details>

**It’s a rendering overlap, not an RP triggered by UNKNOWN.**

- At **168,510,313**, all three kits have **AA**—a valid FIR call.
- The missing call is **Ray at 168,518,957**, about **8.6 kb later**. That makes rows 5 and 7 grey because both compare against Ray.
- Both positions map to **the same image pixel** at the current graphic width.

The Diane–Ray FIR starts at 168,510,313 following a yellow call at 168,508,639. I verified that removing every UNKNOWN row produces **identical segment results**.

So the grey stripe visually overlaps the boundary, but does not cause it.

> make a detailed commit mesage

```text
feat: modernize Visual Phaser workbook handling and RP detection

Restore the original sibling-comparison workflow while adding offline XLSX
support, auditable genetic processing, and RP selection independent of plot
width and resolution.

Genetics and recombination
- Retain legacy classification, repair, and scanning as the default preset.
- Keep improved genetic processing explicitly selectable for comparison.
- Treat UNKNOWN calls as missing evidence without splitting segments,
  adding matching support, clearing conflicts, or extending endpoints.
- Preserve raw classifications and record inferred repairs separately.
- Repair two nearby conflicts that block each other's FIR flank checks,
  requiring surrounding FIR support and a bounded physical span.
- Clear pending HIR conflicts after sufficient informative matching
  observations establish recovery, preserving supported intervening DNA.
- Detect reported HIR/FIR transitions at genomic marker positions rather
  than rounded plot bins.
- Interpret ARP_TOLERANCE as a physical distance in kb, set to 250.
- Make RP positions independent of RESOLUTION and chromosome display width.
- Partition event votes between physical groups and leave tied kit
  assignments unresolved for review.
- Retain explicit historical bin selection for regression and inspection.

Workbook generation and rendering
- Support workbook creation, cousin imports, and realignment without COM.
- Preserve unrelated OOXML content and manual workbook edits during updates.
- Stage output changes with backups and rollback.
- Render one continuous two-band graphic per comparison and chromosome.
- Restore the top chromosome ruler and orange/blue/black FIR/HIR/NIR palette.
- Reserve grey for missing coverage while retaining segment continuity.
- Restore comparison order, B:G widths and borders, and left-aligned row-2
  coordinates.
- Set RESOLUTION to 5 for wider chromosome graphics.
- Record boundary coordinates, candidate evidence, kit votes, and run provenance.

Input handling and configuration
- Normalize supported input formats and audit duplicate marker aliases.
- Reject contradictory calls, ambiguous inputs, and assembly disagreement.
- Make the root VP_configV1.py the authoritative development configuration.
- Generate labeled release defaults through a shared packaging tool.
- Resolve source defaults beside the entry point and frozen defaults beside
  the executable, while preserving explicit custom configuration selection.
- Update build entry points to the current processor.
- Preserve GPL attribution and exclude private DNA and generated workbooks.

Validation
- Add synthetic genetic, RP selection, rendering, configuration, and workbook
  preservation regressions, plus optional office integration tests.
- Verify identical RP boundaries at resolutions 1, 5, and 10 across all
  22 autosomes.
- Verify source DNA hashes and raw comparison states remain unchanged.
- Full suite: 106 passed, 2 optional office integrations skipped.
- Python compilation, PowerShell build-script syntax, and whitespace checks pass.

The improved preset remains experimental. Changed RP calls require further
review; RP counts alone do not establish biological accuracy. Offline workbook
geometry remains estimated, and packaged executables have not been rebuilt.
```

> Pylance is showing 208 "problems"

<details><summary>5 previous messages</summary>

> I’ll check the Pylance settings and diagnostics, then fix code issues and any missing environment configuration.
>
> <details><summary>Ran 6 commands</summary>
>
> - Ran `Get-Content AGENTS.md; rg --files --hidden -g '*pyright*' -g 'settings.json' -g '*.code-workspace' -g 'pyproject.toml' -g '!local-output/**' -g '!.git/**' -g '!.venv/**'; Get-Content requirements-dev.txt; Get-Content requirements.txt; Get-ChildItem .vscode -ErrorAction SilentlyContinue | Select-Object Name; .\.venv\Scripts\python.exe -m pip show pyright basedpyright wxPython pywin32`
> - Ran `Get-ChildItem -Force | Select-Object Name,Mode; Get-Command pyright,basedpyright,node,npm -ErrorAction SilentlyContinue | Select-Object Name,Source; Get-ChildItem 'C:\Users\rjs\.vscode\extensions' -Directory -Filter '*pylance*' -ErrorAction SilentlyContinue | Select-Object FullName; Get-ChildItem 'C:\Users\rjs\.vscode\extensions' -Directory -Filter '*pyright*' -ErrorAction SilentlyContinue | Select-Object FullName`
> - Ran `Get-ChildItem 'C:\Users\rjs\.vscode','C:\Users\rjs\.vscode-insiders','C:\Users\rjs\.cursor','C:\Users\rjs\AppData\Roaming\Code\User' -Force -ErrorAction SilentlyContinue | Select-Object FullName; Get-Content 'C:\Users\rjs\AppData\Roaming\Code\User\settings.json' -ErrorAction SilentlyContinue; Get-ChildItem 'C:\Program Files\nodejs','C:\Users\rjs\AppData\Local\Programs\Microsoft VS Code','C:\Users\rjs\AppData\Local\Programs\Microsoft VS Code Insiders' -ErrorAction SilentlyContinue | Select-Object FullName`
> - Ran `Get-ChildItem 'C:\Users\rjs\.vscode\extensions' -Force | Select-Object Name,Mode; Get-ChildItem 'C:\Users\rjs\AppData\Local\Programs\Microsoft VS Code\4fe60c8b1c\resources\app\extensions' -Directory -ErrorAction SilentlyContinue | Where-Object Name -Match 'python|pylance' | Select-Object FullName; Get-Content .venv/pyvenv.cfg; Get-ChildItem 'C:\Users\rjs\AppData\Roaming\Code\logs' -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 2 FullName`
> - Ran `Get-ChildItem 'C:\Users\rjs\.vscode\extensions\ms-python.vscode-pylance-2026.4.1\dist' | Select-Object Name,Length; Get-ChildItem 'C:\Users\rjs\AppData\Roaming\Code\logs' -Directory | Sort-Object LastWriteTime -Descending | Select-Object -First 2 -ExpandProperty FullName; Get-ChildItem 'C:\Users\rjs\AppData\Local\Programs\Microsoft VS Code\4fe60c8b1c' -Filter '*node*' -Recurse -File -ErrorAction SilentlyContinue | Select-Object -First 8 FullName`
> - Ran `rg --files 'C:\Users\rjs\AppData\Roaming\Code\logs\20261207T152024' | Select-String -Pattern 'pylance|python|exthost' | Select-Object -First 18; Get-Content 'C:\Users\rjs\.vscode\extensions\ms-python.vscode-pylance-2026.4.1\package.json' -TotalCount 30; .\.venv\Scripts\python.exe -m pip cache list pyright`
>
> </details>
>
> I found a stale Pylance search path pointing to a different checkout under `C:\Users\Ray`, and there are no workspace overrides. The project’s Python environment has the main dependencies installed.
>
> I’ll run a matching static checker to identify the code diagnostics, then correct the workspace path settings.
>
> <details><summary>Created 2 files, ran 8 commands</summary>
>
> - Ran `.\.venv\Scripts\python.exe -m pip install pyright`
> - Ran `Get-Content 'C:\Users\rjs\AppData\Roaming\Code\logs\20261207T152024\window1\exthost\ms-python.python\Python Language Server.log' -Tail 50; Get-Content 'C:\Users\rjs\AppData\Roaming\Code\logs\20261207T152024\window1\mcpServer.ms-python.vscode-pylancepylance mcp server.log' -Tail 15`
> - Ran `.\.venv\Scripts\python.exe -m pip install pyright --retries 0 --timeout 20`
> - Ran `rg -n 'NODE|nodeenv|CACHE' .venv/Lib/site-packages/pyright/node.py .venv/Lib/site-packages/pyright/_utils.py; Get-Content .venv/Lib/site-packages/pyright/node.py -TotalCount 130`
> - Ran `.\.venv\Scripts\python.exe -m pip install 'pyright[nodejs]' --retries 0 --timeout 20`
> - Ran `Get-Content .venv/Lib/site-packages/pyright/utils.py | Select-Object -First 90; Get-Content pytest.ini`
> - Wrote `./.vscode/settings.json` (+5 -0)
> - Wrote `./pyrightconfig.json` (+12 -0)
> - Ran `$env:PYRIGHT_PYTHON_CACHE_DIR = Join-Path (Get-Location) 'local-output/pyright-cache'; .\.venv\Scripts\python.exe -c "import subprocess,sys; from pathlib import Path; p=Path('local-output/typecheck'); p.mkdir(parents=True,exist_ok=True); r=subprocess.run([sys.executable,'-m','pyright','--outputjson'],capture_output=True); (p/'before.json').write_bytes(r.stdout); print(r.stderr.decode(errors='replace')); import json,collections; d=json.loads(r.stdout); print(d['summary']); print(collections.Counter(Path(x['file']).relative_to(Path.cwd()).as_posix() for x in d['generalDiagnostics'])); print(collections.Counter(x.get('rule') for x in d['generalDiagnostics']))"`
> - Ran `.\.venv\Scripts\python.exe -c "import json; from pathlib import Path; d=json.loads(Path('local-output/typecheck/before.json').read_bytes());
> for x in d['generalDiagnostics']:
>  if x['rule'] in ['reportMissingImports','reportMissingModuleSource']: print(Path(x['file']).relative_to(Path.cwd()),x['range']['start']['line']+1,x['rule'],x['message'])
> "`
>
> </details>
>
> System error
>
> You’ve hit your usage limit. Upgrade to Pro (https://chatgpt.com/explore/pro), visit https://chatgpt.com/settings/usage to purchase more credits or try again at 11:28 PM.
</details>

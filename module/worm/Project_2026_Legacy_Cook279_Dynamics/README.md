# Legacy Cook279 dynamics and experiment scripts

This is the preserved, project-authored Julia implementation formerly under `fundamental/scripts`, its component tests/configs formerly under `fundamental/test` and `fundamental/configs`, and shared substrate used by the 07/08 prototype experiments. It is retained for comparison and historical reproduction, not loaded by `fundamental/worm/run.sh`.

The code uses explicit current-equation, muscle-map and body assumptions documented in the old task reports. It has not been validated by the new official Cook/PPC profile. Old outputs remain under `fundamental/output/` and are not renamed as successful results of the new baseline.

The odor and food feature files now live in their own Project modules. They share the code in `scripts/` through explicit source includes; this is a Project-to-Project dependency, not an official modWorm integration. Several old commands still expect the repository root as the process working directory. Treat these as historical experiment entry points until independently path-audited.

Recovery of the exact pre-migration code: see `docs/migration/08-4/backup_manifest.json` and the archive outside the Git worktree at `/work/a-uchida/research/.migration-backup-08-4/source_candidates_before_cleanup.tar.gz`.

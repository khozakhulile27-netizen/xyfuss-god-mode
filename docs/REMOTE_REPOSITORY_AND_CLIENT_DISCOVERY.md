# Remote Repository and Client Discovery

## Scope
XYFUSS can search its own registered public service/capability catalogue and perform bounded, read-only analysis of a **public GitHub repository** at a pinned commit.

## Client discovery
- Searches registered, available services and capabilities only.
- Returns a deliberately limited public description and a next step.
- Does not expose executors, internal metadata, private records, owner controls or other clients' data.
- A catalogue match is not a promise of availability, delivery or payment.

## Remote repository analysis
- Accepts a GitHub `owner/name` identity and a branch name.
- Rejects private repositories in this workflow, even if a GitHub token is configured.
- Resolves the branch to a full commit SHA and tree SHA before reading source files.
- Reads only bounded UTF-8 text files from an allow-list of file extensions.
- Excludes environment files, credentials, build outputs, backups, Git metadata, and GitHub workflow files.
- Limits the repository tree to 5,000 entries, each file to 256 KiB, the snapshot to 120 files and 3 MiB.
- Analyses a temporary snapshot using the existing RepositoryIntelligence service.
- Deletes the temporary snapshot after analysis.
- Never executes source code, writes to the remote repository, creates branches, or opens pull requests.

## Approval boundary
Remote analysis is read-only. Any later proposal to change a client repository must be a separate workflow with client identity, repository ownership/permission checks, an exact commit-bound proposal, explicit scoped approval, isolated execution, tests, diff review and a separate merge decision. The current remote-analysis services do not implement those write capabilities.

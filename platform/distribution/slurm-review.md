# Slurm 22.05.8 in the Debian amd64 guest

This review applies to the unchanged Debian binaries slurm-client,
slurm-wlm-basic-plugins, slurmctld and slurmd at 22.05.8-4+deb12u3.
The four copyright records in `licences/notices/` are byte-identical.
The guest includes these packages on the GPU infrastructure disk.

## Licence basis

The Debian copyright record uses “None” for ten groups covering 25
paths. Its definition says those files lack an explicit file-level
licence and the packager assumes the main terms apply. The basis for
using Slurm here is the upstream release's express grant, with the
exceptions specified there. Read the following files alongside this note.

- `COPYING` covers Slurm code and documentation under the GPL. It directs
  readers to individual contributed tools for any different terms.
- `DISCLAIMER` and the legal section of `README.rst` state the project
  terms. The grant is GPL version 2 or later.
- `LICENSE.OpenSSL` and `COPYING` describe a linking exception limited
  to the portions whose individual terms allow it. Retain file-specific
  terms. Do not assume the exception applies to every source file.

## Path review

The adjacent `paths.txt` is extracted from the Debian record. The
25 paths comprise 11 test files, three Autoconf macros and 11 contributed
tool files. The tests cover Expect and PMIx. The macros detect Cray,
HPE Slingshot and UCX. Keep those build inputs with the complete source.

The contributed files belong to Cray configuration generators, seff and
smail, SGI topology conversion and sgather. Review of these files and
their accompanying documentation found no alternate licence grant or
restriction overriding the package terms. Several carry copyright or
all-rights-reserved lines. Those notices remain intact. None of the
listed tools, templates or tests is installed as a separate file in the
reviewed disks. The Cray and PMIx Slurm plugins have separate source
paths from the contributed tools and PMIx tests.

The original tarball, Debian patch archive and signed source descriptor
are included unmodified in `licences/sources/`. This assessment relies on
the upstream package grant for that intact distribution. It does not
establish independent permission to extract, relicense or republish
individual contributed tools. Reassess changes to packages or scope.

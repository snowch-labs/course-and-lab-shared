# Browser Linux release decisions

**Held on 16 December 2026.** The correction and rc.3 are different
deliveries. Work on evidence can proceed together. Each publication
decision applies only to the exact material under review.

## Two checks to start now

1. The owner should appoint a maintainer. Keep both backup objects private,
   encrypted at rest, versioned and separately controlled. Retrieve them
   from outside the build environment. Run the [combined drill](../../platform/binary-release/README.md#combined-recovery-drill)
   and preserve the retrieval evidence. Local compression and restoration
   alone leave this decision open.
2. The owner should seek qualified advice on redistribution rights for
   each affected work, corrective delivery and any necessary reinstatement.
   Record a dated outcome privately. The number of earlier recipients
   remains unknown. Preserve the original inventories and delivery records.
   Do not infer permission from removal of the earlier downloads.

## Engineering evidence

The scope is the six files in the private delivery inventory beginning
`d92b04f0`. The tests below did not change any guest file.

### kmod and OpenSSL

We compared two disposable host builds from the same pinned
`kmod_30+20221128-1.dsc` and its original and Debian tarballs.
The [relink test](../../platform/distribution/rc3/relink-kmod.sh)
provides the pins, extraction and configuration. For the comparison build
the unmodified tools first, once with `--with-openssl` and once with
`--without-openssl`. Use separate clean directories. Inspect each
`tools/kmod` with `readelf -d`. Invoke it via symlinks named `depmod` and
`modinfo`. Use the verified base disk's extracted module tree as ROOT.

```sh
depmod -n -b "$ROOT" 6.1.0-59-amd64 > dependencies.txt
find "$ROOT/lib/modules/6.1.0-59-amd64" -name '*.ko' -exec modinfo {} \; > metadata.txt
```

Use the respective build's symlinks first in PATH. Both dependency
outputs hashed to `175060a2ea2565f893244a9fa8b9322c18abe0b873160f698018edb4b36dee39`
in this environment. All 382 modules had matching pre-signature fields.
The second build removed libcrypto from the tool's direct dependencies.
All 382 signer fields became empty and SHA-256 became unknown. This
measures metadata display. It says nothing about kernel signature enforcement.
Both host builds also passed the modified internal library relink probe.

Retain the reviewed guest pending a decision. Replacing the tool alone
leaves the separate libkmod shared object linked with libcrypto. The base
has 23 direct libcrypto clients and the C layer has three. Review the
GPL-2-or-later tools, LGPL-2.1-or-later internal library and shared helpers,
and Apache-2.0 OpenSSL together. Check whether compatible later terms can
be elected for every relevant file. The package declaration alone cannot
resolve that choice. If the choice is unsupported, rebuild both kmod outputs
and assess lost functionality, modules, notices, source and relinking
before accepting new guest bytes.

### Compiler permissions and notices

- The complete source includes GCC's exception text in the libgcc-12-dev
  notice. Assess independent modules and eligible compilation processes
  for each combined work. Retain the terms for standalone libraries,
  sanitizers and libquadmath separately. Historical object evidence covers
  specific BusyBox and tini-static inputs. The soft-fp files addtf3, letf2,
  multf3 and unordtf2 have distinct linking permissions.
- The clang-14 notice includes LLVM exceptions. Do not extend an object
  output exception to distributing the compiler. Preserve Rust, firmware,
  documentation and individual file terms. Resolve remaining exceptions
  and unlabelled Linux headers against the original source.
- The proposed notices include NetBSD, Bill Paul, CMU, KTH and RSA
  wording. Python _dbm and SASL libsasldb directly reference Berkeley DB
  on the C layer. Preserve the three source directions. Check the final
  claims and individual files against the [attribution evidence](../../platform/correspondence/ASSESSMENT.md).
  Repeat review if a downstream course adapts a manual, adds an image,
  advertises a component or changes the delivery route.

CI checks selected text, dependency and file markers for drift. It cannot
decide compatibility, applicability, legal rights or complete attribution.

## Release order after clearance

| Step | Evidence to record before proceeding |
|---|---|
| Historical source correction | Resolve rights, sign-off on the [notice](../../platform/source-release/NOTICE.md), prior recipient plan, independent restore and owner approval. Keep withdrawn binaries unavailable. Verify the authorised correction anonymously before directing recipients to it. |
| rc.3 sources | Record technical review, security, licensing, recovery, delivery terms and distinct owner approval against the reviewed controls. Verify all source links anonymously, including versions, redirects, sizes, hashes, extraction and notices. |
| Offline binary | Bind the verified source tag commit and access review, obtain separate approval and check the embedded complete source. Repeat anonymous verification after release. |
| Browser Linux on Pages | Require a separate decision on equivalent source access and deployment. Test direct source links and keyboard access before starting a VM. Keep the adjacent-source option available. |

Use the protected workflows and separate reviewed decision changes.
No stage grants authority for the next one. Keep a dated incident record
and stop affected distribution if a source disappears. Contact earlier
recipients and mirrors only with separate authority. Follow the
[remediation policy](../licence-compliance-and-remediation.md).

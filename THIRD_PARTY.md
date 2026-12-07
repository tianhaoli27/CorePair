# Third-party inputs and notices

| Component | Location and use | License or attribution |
| --- | --- | --- |
| OpenSSL 3 | System `libcrypto` for SHA-256 in the factor writer and reader. | [Apache License 2.0](https://openssl-library.org/source/license/index.html). The repository carries no copy of `libcrypto`. |
| NumPy and pandas | Installed Python libraries used for independent or historical verification. | [NumPy BSD-3-Clause](https://numpy.org/doc/stable/license.html) and [pandas BSD-3-Clause](https://github.com/pandas-dev/pandas/blob/main/LICENSE). |
| Matplotlib | Installed renderer for exhibit plots. | [Matplotlib license and bundled notices](https://matplotlib.org/stable/project/license.html). |
| SciPy | Installed only for some archived candidate-screening analyses. | [SciPy BSD-3-Clause and bundled notices](https://github.com/scipy/scipy/blob/main/LICENSE.txt). |
| NetworkX Graph Atlas | Bundled `atlas.dat.gz` fixtures in `residual/`, `weights/atlas/`, and earlier data archives. | BSD-3-Clause notices accompany the copies in [`residual/`](residual/ATLAS_LICENSE.txt) and [`weights/atlas/`](weights/atlas/ATLAS_LICENSE.txt). The [NetworkX Graph Atlas documentation](https://networkx.org/documentation/stable/reference/generated/networkx.generators.atlas.graph_atlas_g.html) describes the original atlas resource. |
| Stanford SNAP data | Upstream graph inputs; benchmark outputs include vertex IDs and derived measurements. | Use the [dataset-specific source citations](REPRODUCIBILITY.md#datasets). The [SNAP software license](https://snap.stanford.edu/snap/license.html) applies to its software. |
| Historical tools and benchmark receipts | Frozen Windows MinGW builds, Linux GCC/libstdc++ and optional OpenMP or MPI runs, prior manuscript styles and external-engine result ledgers. | The archived Linux binaries link to system runtimes. See the [GCC Runtime Library Exception](https://www.gnu.org/licenses/gcc-exception-3.1.html) and [MinGW-w64 runtime notices](https://www.mingw-w64.org/license/). Bundled source and runtime notices remain with their respective components. |

The copyright and MIT notice supplied with the earlier artifact is preserved at [`provenance/licenses/CorePair-LICENSE.txt`](provenance/licenses/CorePair-LICENSE.txt). The manuscript has its own included license and follows the [PVLDB article template](https://github.com/vldbproceedings/VLDB-Template). Third-party source files, data, templates and runtime components retain their respective terms and embedded notices; the CorePair notice does not replace them.

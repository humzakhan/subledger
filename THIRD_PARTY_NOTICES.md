# Third-party notices

Subledger's source distribution and wheel include the currency lookup table
below. Installers obtain Python dependencies separately. Users fetch model
weights through the registry. [Licensing guide](https://github.com/humzakhan/subledger/blob/main/docs/licensing.md).

## Currency lookup table

`subledger/core/iso4217.json` maps currency codes to minor-unit exponents. The
source was `table.xml` in `iso4217` 1.16.20260101, a Python package by Hong
Minhee. The table uses ISO 4217 List One, which SIX Financial Information AG
maintains. Subledger records the source snapshot and its filtering in the JSON.

ISO offers free use of its currency codes. The Python package declares Public
Domain. Those statements cover different things. Rights in any underlying
compiled table or bulk data remain a separate question for a wider redistribution
review. [ISO 4217 currency codes](https://www.iso.org/iso-4217-currency-codes.html),
[`iso4217` 1.16.20260101 on PyPI](https://pypi.org/project/iso4217/1.16.20260101/).

## Locked Python dependencies

This inventory covers all 115 third-party name and version pairs in the preview
lock, including alternatives for other platforms and developer tools. The group
column shows which installs can reach the package on a supported lock platform.
`core` is the default install. `train`, `mcp`, `cuda` and `mlx` are extras. `dev`
contains development tools. The package links point to the source index for the
locked distributions. [Preview dependency lock](https://github.com/humzakhan/subledger/blob/main/uv.lock).

The declaration column records the package's installed WSL metadata or a reviewed
version pin from the cross-platform allowlist. A declaration can be an SPDX
expression or a legacy name. An `AND` expression can cover several components.
An `OR` expression can give a choice of licences. Metadata is a record of what
publishers declared. An audit of a redistributed bundle also needs the actual
wheels, their licence and notice files, and any bundled native components.
[Reviewed licence allowlist](https://github.com/humzakhan/subledger/blob/main/tools/licence_allowlist.txt).

Before redistributing dependencies, use each selected artifact's licence files
to determine which notices, licence copies, change markings and source offers
apply. For example, see Apache-2.0 section 4 and MPL-2.0 sections 3.1 and 3.2.
CUDA users must review the NVIDIA terms for their installed components.
[Apache License 2.0](https://www.apache.org/licenses/LICENSE-2.0),
[Mozilla Public License 2.0](https://www.mozilla.org/en-US/MPL/2.0/),
[NVIDIA CUDA Toolkit terms](https://docs.nvidia.com/cuda/eula/).

| Distribution | Locked version | Install groups | Declared licence | Evidence |
| --- | --- | --- | --- | --- |
| [accelerate](https://pypi.org/project/accelerate/1.16.0/) | `1.16.0` | cuda | Apache Software License | WSL metadata |
| [annotated-doc](https://pypi.org/project/annotated-doc/0.0.7/) | `0.0.7` | core, cuda, mlx | MIT | WSL metadata |
| [annotated-types](https://pypi.org/project/annotated-types/0.8.0/) | `0.8.0` | core, cuda, mcp, mlx | MIT | WSL metadata |
| [anyio](https://pypi.org/project/anyio/4.16.0/) | `4.16.0` | cuda, mcp, mlx | MIT | WSL metadata |
| [attrs](https://pypi.org/project/attrs/26.1.0/) | `26.1.0` | core, mcp, dev | MIT | WSL metadata |
| [bitsandbytes](https://pypi.org/project/bitsandbytes/0.51.0/) | `0.51.0` | cuda | MIT | WSL metadata |
| [cffi](https://pypi.org/project/cffi/2.1.1/) | `2.1.1` | mcp | MIT-0 | WSL metadata |
| [click](https://pypi.org/project/click/8.5.1/) | `8.5.1` | cuda, mcp, mlx, dev | BSD-3-Clause | WSL metadata |
| [cloudpickle](https://pypi.org/project/cloudpickle/3.1.3/) | `3.1.3` | train | BSD-3-Clause | WSL metadata |
| [colorama](https://pypi.org/project/colorama/0.4.6/) | `0.4.6` | core, cuda, dev | BSD License | reviewed pin |
| [coverage](https://pypi.org/project/coverage/7.18.0/) | `7.18.0` | dev | Apache-2.0 | WSL metadata |
| [cryptography](https://pypi.org/project/cryptography/51.0.1/) | `51.0.1` | mcp | Apache-2.0 OR BSD-3-Clause | WSL metadata |
| [cuda-bindings](https://pypi.org/project/cuda-bindings/13.5.1/) | `13.5.1` | cuda | Apache-2.0 | WSL metadata |
| [cuda-pathfinder](https://pypi.org/project/cuda-pathfinder/1.10.2/) | `1.10.2` | cuda | Apache-2.0 | WSL metadata |
| [cuda-toolkit](https://pypi.org/project/cuda-toolkit/13.2.2/) | `13.2.2` | cuda | none declared | reviewed pin |
| [duckdb](https://pypi.org/project/duckdb/2.0.1/) | `2.0.1` | core | MIT License | WSL metadata |
| [execnet](https://pypi.org/project/execnet/2.1.2/) | `2.1.2` | dev | MIT | WSL metadata |
| [filelock](https://pypi.org/project/filelock/4.7.0/) | `4.7.0` | cuda, mlx | MIT | WSL metadata |
| [fsspec](https://pypi.org/project/fsspec/2026.9.0/) | `2026.9.0` | cuda, mlx | BSD-3-Clause | WSL metadata |
| [grimp](https://pypi.org/project/grimp/3.21/) | `3.21` | dev | BSD License | WSL metadata |
| [h11](https://pypi.org/project/h11/0.16.0/) | `0.16.0` | cuda, mcp, mlx | MIT License | WSL metadata |
| [hatchling](https://pypi.org/project/hatchling/1.33.0/) | `1.33.0` | dev | MIT | WSL metadata |
| [hf-xet](https://pypi.org/project/hf-xet/1.8.2/) | `1.8.2` | cuda, mlx | Apache-2.0 | WSL metadata |
| [httpcore2](https://pypi.org/project/httpcore2/2.18.1/) | `2.18.1` | cuda, mcp, mlx | BSD-3-Clause | WSL metadata |
| [httpx2](https://pypi.org/project/httpx2/2.18.1/) | `2.18.1` | cuda, mcp, mlx | BSD-3-Clause | WSL metadata |
| [huggingface-hub](https://pypi.org/project/huggingface-hub/2.8.0/) | `2.8.0` | cuda, mlx | Apache Software License | WSL metadata |
| [idna](https://pypi.org/project/idna/3.22/) | `3.22` | cuda, mcp, mlx | BSD-3-Clause | WSL metadata |
| [import-linter](https://pypi.org/project/import-linter/2.18/) | `2.18` | dev | BSD License | WSL metadata |
| [iniconfig](https://pypi.org/project/iniconfig/2.3.1/) | `2.3.1` | dev | MIT | WSL metadata |
| [jinja2](https://pypi.org/project/jinja2/3.1.6/) | `3.1.6` | cuda, mlx | BSD License | WSL metadata |
| [joblib](https://pypi.org/project/joblib/1.6.0/) | `1.6.0` | train | BSD-3-Clause | WSL metadata |
| [jsonschema](https://pypi.org/project/jsonschema/4.26.0/) | `4.26.0` | core, mcp | MIT | WSL metadata |
| [jsonschema-specifications](https://pypi.org/project/jsonschema-specifications/2025.9.1/) | `2025.9.1` | core, mcp | MIT | WSL metadata |
| [kernels](https://pypi.org/project/kernels/0.19.3/) | `0.19.3` | cuda, mlx | Apache-2.0 | WSL metadata |
| [markdown-it-py](https://pypi.org/project/markdown-it-py/4.4.0/) | `4.4.0` | core, cuda, mlx, dev | MIT License | WSL metadata |
| [markupsafe](https://pypi.org/project/markupsafe/3.0.4/) | `3.0.4` | cuda, mlx | BSD-3-Clause | WSL metadata |
| [mcp](https://pypi.org/project/mcp/2.4.0/) | `2.4.0` | mcp | MIT License | WSL metadata |
| [mcp-types](https://pypi.org/project/mcp-types/2.4.0/) | `2.4.0` | mcp | MIT License | WSL metadata |
| [mdurl](https://pypi.org/project/mdurl/0.1.2/) | `0.1.2` | core, cuda, mlx, dev | MIT License | WSL metadata |
| [mlx](https://pypi.org/project/mlx/0.33.0/) | `0.33.0` | mlx | MIT | reviewed pin |
| [mlx-lm](https://pypi.org/project/mlx-lm/0.32.2/) | `0.32.2` | mlx | MIT | reviewed pin |
| [mlx-metal](https://pypi.org/project/mlx-metal/0.33.0/) | `0.33.0` | mlx | MIT | reviewed pin |
| [mpmath](https://pypi.org/project/mpmath/1.3.0/) | `1.3.0` | cuda, mlx | BSD License | WSL metadata |
| [narwhals](https://pypi.org/project/narwhals/2.31.0/) | `2.31.0` | train | MIT | WSL metadata |
| [networkx](https://pypi.org/project/networkx/3.7/) | `3.7` | cuda, mlx | BSD-3-Clause | WSL metadata |
| [nodeenv](https://pypi.org/project/nodeenv/1.12.0/) | `1.12.0` | dev | BSD License | WSL metadata |
| [numpy](https://pypi.org/project/numpy/2.5.5/) | `2.5.5` | core, cuda, mlx, train | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | WSL metadata |
| [nvidia-cublas](https://pypi.org/project/nvidia-cublas/13.4.1.3/) | `13.4.1.3` | cuda | LicenseRef-NVIDIA-Proprietary | reviewed pin |
| [nvidia-cublas](https://pypi.org/project/nvidia-cublas/13.4.3.11/) | `13.4.3.11` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cuda-cccl](https://pypi.org/project/nvidia-cuda-cccl/13.3.5.0.6/) | `13.3.5.0.6` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cuda-cupti](https://pypi.org/project/nvidia-cuda-cupti/13.2.86/) | `13.2.86` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cuda-nvrtc](https://pypi.org/project/nvidia-cuda-nvrtc/13.2.86/) | `13.2.86` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cuda-runtime](https://pypi.org/project/nvidia-cuda-runtime/13.2.86/) | `13.2.86` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cudnn-cu13](https://pypi.org/project/nvidia-cudnn-cu13/9.28.1.4/) | `9.28.1.4` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cufft](https://pypi.org/project/nvidia-cufft/12.2.0.57/) | `12.2.0.57` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cufile](https://pypi.org/project/nvidia-cufile/1.17.1.22/) | `1.17.1.22` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-curand](https://pypi.org/project/nvidia-curand/10.4.2.66/) | `10.4.2.66` | cuda | LicenseRef-NVIDIA-Proprietary | reviewed pin |
| [nvidia-cusolver](https://pypi.org/project/nvidia-cusolver/12.2.0.11/) | `12.2.0.11` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cusparse](https://pypi.org/project/nvidia-cusparse/12.7.10.12/) | `12.7.10.12` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-cusparselt-cu13](https://pypi.org/project/nvidia-cusparselt-cu13/0.8.1.post1/) | `0.8.1.post1` | cuda | NVIDIA Proprietary Software | WSL metadata |
| [nvidia-nccl-cu13](https://pypi.org/project/nvidia-nccl-cu13/2.32.3/) | `2.32.3` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-nvjitlink](https://pypi.org/project/nvidia-nvjitlink/13.5.79/) | `13.5.79` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-nvshmem-cu13](https://pypi.org/project/nvidia-nvshmem-cu13/3.8.0/) | `3.8.0` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [nvidia-nvtx](https://pypi.org/project/nvidia-nvtx/13.2.86/) | `13.2.86` | cuda | LicenseRef-NVIDIA-Proprietary | WSL metadata |
| [opentelemetry-api](https://pypi.org/project/opentelemetry-api/1.46.2/) | `1.46.2` | mcp | Apache-2.0 | WSL metadata |
| [packaging](https://pypi.org/project/packaging/26.4/) | `26.4` | cuda, mlx, dev | Apache-2.0 OR BSD-2-Clause | WSL metadata |
| [pathspec](https://pypi.org/project/pathspec/1.1.1/) | `1.1.1` | dev | Mozilla Public License 2.0 (MPL 2.0) | WSL metadata |
| [peft](https://pypi.org/project/peft/0.22.0/) | `0.22.0` | cuda | Apache Software License | WSL metadata |
| [platformdirs](https://pypi.org/project/platformdirs/4.16.0/) | `4.16.0` | core | MIT | WSL metadata |
| [pluggy](https://pypi.org/project/pluggy/1.7.0/) | `1.7.0` | dev | MIT License | WSL metadata |
| [protobuf](https://pypi.org/project/protobuf/7.37.1/) | `7.37.1` | mlx | BSD-3-Clause | reviewed pin |
| [psutil](https://pypi.org/project/psutil/7.2.2/) | `7.2.2` | cuda | BSD-3-Clause | WSL metadata |
| [pyarrow](https://pypi.org/project/pyarrow/27.0.0/) | `27.0.0` | core | Apache-2.0 | WSL metadata |
| [pycparser](https://pypi.org/project/pycparser/3.12/) | `3.12` | mcp | BSD-3-Clause | WSL metadata |
| [pydantic](https://pypi.org/project/pydantic/2.14.4/) | `2.14.4` | core, cuda, mcp, mlx | MIT | WSL metadata |
| [pydantic-core](https://pypi.org/project/pydantic-core/2.50.5/) | `2.50.5` | core, cuda, mcp, mlx | MIT | WSL metadata |
| [pygments](https://pypi.org/project/pygments/2.21.1/) | `2.21.1` | core, cuda, mlx, dev | BSD-2-Clause | WSL metadata |
| [pyjwt](https://pypi.org/project/pyjwt/2.15.1/) | `2.15.1` | mcp | MIT | WSL metadata |
| [pyright](https://pypi.org/project/pyright/1.1.414/) | `1.1.414` | dev | MIT | WSL metadata |
| [pytest](https://pypi.org/project/pytest/9.2.0/) | `9.2.0` | dev | MIT | WSL metadata |
| [pytest-cov](https://pypi.org/project/pytest-cov/7.1.0/) | `7.1.0` | dev | MIT | WSL metadata |
| [pytest-xdist](https://pypi.org/project/pytest-xdist/3.9.0/) | `3.9.0` | dev | MIT | WSL metadata |
| [python-multipart](https://pypi.org/project/python-multipart/0.0.37/) | `0.0.37` | mcp | Apache-2.0 | WSL metadata |
| [pywin32](https://pypi.org/project/pywin32/312/) | `312` | mcp | Python Software Foundation License | reviewed pin |
| [pyyaml](https://pypi.org/project/pyyaml/6.0.5/) | `6.0.5` | core, cuda, mlx | MIT License | WSL metadata |
| [referencing](https://pypi.org/project/referencing/0.37.0/) | `0.37.0` | core, mcp, dev | MIT | WSL metadata |
| [regex](https://pypi.org/project/regex/2026.12.19/) | `2026.12.19` | cuda, mlx | Apache-2.0 AND CNRI-Python | WSL metadata |
| [rich](https://pypi.org/project/rich/15.0.0/) | `15.0.0` | core, cuda, mlx, dev | MIT License | WSL metadata |
| [rpds-py](https://pypi.org/project/rpds-py/2026.9.1/) | `2026.9.1` | core, mcp, dev | MIT | WSL metadata |
| [ruff](https://pypi.org/project/ruff/0.17.8/) | `0.17.8` | dev | MIT | WSL metadata |
| [safetensors](https://pypi.org/project/safetensors/0.8.0/) | `0.8.0` | core, cuda, mlx | Apache Software License | WSL metadata |
| [scikit-learn](https://pypi.org/project/scikit-learn/1.10.0/) | `1.10.0` | train | BSD-3-Clause | WSL metadata |
| [scipy](https://pypi.org/project/scipy/1.18.1/) | `1.18.1` | train | BSD License | WSL metadata |
| [sentencepiece](https://pypi.org/project/sentencepiece/0.2.3/) | `0.2.3` | mlx | Apache-2.0 | reviewed pin |
| [setuptools](https://pypi.org/project/setuptools/84.2.1/) | `84.2.1` | cuda, mlx | MIT | WSL metadata |
| [shellingham](https://pypi.org/project/shellingham/1.5.4/) | `1.5.4` | core, cuda, mlx | ISC License (ISCL) | WSL metadata |
| [sse-starlette](https://pypi.org/project/sse-starlette/4.0.1/) | `4.0.1` | mcp | BSD-3-Clause | WSL metadata |
| [starlette](https://pypi.org/project/starlette/1.11.2/) | `1.11.2` | mcp | BSD-3-Clause | WSL metadata |
| [sympy](https://pypi.org/project/sympy/1.14.0/) | `1.14.0` | cuda, mlx | BSD License | WSL metadata |
| [threadpoolctl](https://pypi.org/project/threadpoolctl/3.8.0/) | `3.8.0` | train | BSD-3-Clause | WSL metadata |
| [tokenizers](https://pypi.org/project/tokenizers/0.23.3/) | `0.23.3` | cuda, mlx | Apache Software License | WSL metadata |
| [tomlkit](https://pypi.org/project/tomlkit/0.15.3/) | `0.15.3` | cuda, mlx, dev | MIT | WSL metadata |
| [torch](https://pypi.org/project/torch/2.16.0/) | `2.16.0` | mlx | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | reviewed pin |
| [torch](https://download.pytorch.org/whl/cu132/torch/) | `2.16.0+cu132` | cuda | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | WSL metadata |
| [tqdm](https://pypi.org/project/tqdm/4.70.2/) | `4.70.2` | cuda, mlx | MPL-2.0 AND MIT | WSL metadata |
| [transformers](https://pypi.org/project/transformers/5.27.1/) | `5.27.1` | cuda, mlx | Apache 2.0 License | WSL metadata |
| [triton](https://pypi.org/project/triton/3.9.0/) | `3.9.0` | cuda | MIT | WSL metadata |
| [trove-classifiers](https://pypi.org/project/trove-classifiers/2026.9.21.13/) | `2026.9.21.13` | dev | Apache Software License | WSL metadata |
| [truststore](https://pypi.org/project/truststore/0.10.5/) | `0.10.5` | cuda, mcp, mlx | MIT | WSL metadata |
| [typer](https://pypi.org/project/typer/0.29.5/) | `0.29.5` | core, cuda, mlx | MIT | WSL metadata |
| [types-jsonschema](https://pypi.org/project/types-jsonschema/4.26.0.20261220/) | `4.26.0.20261220` | dev | Apache-2.0 | WSL metadata |
| [types-pyyaml](https://pypi.org/project/types-pyyaml/6.0.12.20261220/) | `6.0.12.20261220` | dev | Apache-2.0 | WSL metadata |
| [typing-extensions](https://pypi.org/project/typing-extensions/4.16.0/) | `4.16.0` | core, cuda, mcp, mlx, dev | PSF-2.0 | WSL metadata |
| [typing-inspection](https://pypi.org/project/typing-inspection/0.4.5/) | `0.4.5` | core, cuda, mcp, mlx | MIT | WSL metadata |
| [uvicorn](https://pypi.org/project/uvicorn/0.58.0/) | `0.58.0` | mcp | BSD-3-Clause | WSL metadata |

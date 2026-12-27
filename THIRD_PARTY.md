# What this kit uses

None of this is in the repository. Setup or the first run downloads it from the places
below; for the app on the website, `kit/site.py` does. Each keeps its own licence; the
licence texts are at the links.

## Models

| What | From | Licence |
| --- | --- | --- |
| Hy-MT3 1.8B, 7B (Q8), 30B-A3B, by Tencent | [1.8B](https://huggingface.co/tencent/Hy-MT3-1.8B-GGUF), [7B](https://huggingface.co/tencent/Hy-MT3-7B-GGUF), [30B](https://huggingface.co/tencent/Hy-MT3-30B-A3B-GGUF) | Apache-2.0 |
| Hy-MT3 7B (IQ4_XS), made smaller by Xylolabs | [Xylolabs/Hy-MT3-7B-GGUF](https://huggingface.co/Xylolabs/Hy-MT3-7B-GGUF) | Apache-2.0 |
| Kokoro-82M, by hexgrad | [model card](https://huggingface.co/hexgrad/Kokoro-82M); files from [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) | Apache-2.0 |

In the browser the app uses Tencent's own smaller file of the 1.8B model (Q4_K_M, from the
same page), and [onnx-community's files](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX)
of Kokoro-82M, also Apache-2.0. The browser gets them from Hugging Face, not from the website.

Kokoro's authors credit two CC BY recordings in its training data:
[Koniwa](https://github.com/koniwa/koniwa) (CC BY 3.0) and
[SIWIS](https://datashare.ed.ac.uk/handle/10283/2353) (CC BY 4.0).

## Programs

| What | Used for | Licence |
| --- | --- | --- |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | running the translation model | MIT |
| [ffmpeg](https://ffmpeg.org) | audio files. Mac: installed by you. Windows: [gyan.dev build](https://github.com/GyanD/codexffmpeg). Linux: [BtbN build](https://github.com/BtbN/FFmpeg-Builds) | GPL for these builds |
| [uv](https://github.com/astral-sh/uv) | installing Python on Windows and Linux | Apache-2.0 or MIT |
| NVIDIA CUDA runtime, packed by llama.cpp | NVIDIA cards only | NVIDIA's own terms |

## Python packages

| Package | Used for | Licence |
| --- | --- | --- |
| [kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx) | running the voice | MIT |
| [onnxruntime](https://onnxruntime.ai) | running the voice | MIT |
| [espeakng-loader](https://github.com/thewh1teagle/espeakng-loader), which contains [espeak-ng](https://github.com/espeak-ng/espeak-ng) | pronunciation | MIT; **GPL-3.0** for espeak-ng |
| [phonemizer](https://github.com/bootphon/phonemizer) | pronunciation | **GPL-3.0** |
| [mobi](https://github.com/iscc/mobi), from [KindleUnpack](https://github.com/kevinhendricks/KindleUnpack) | Kindle files | **GPL-3.0** |
| [pypandoc_binary](https://github.com/JessicaTegner/pypandoc), which contains [pandoc](https://pandoc.org) | Word, ODT, RTF, FB2 | MIT; **GPL-2.0 or later** for pandoc |
| [pypdf](https://github.com/py-pdf/pypdf) | PDF | BSD-3-Clause |
| [lxml](https://lxml.de) | EPUB and HTML | BSD-3-Clause |
| [markdownify](https://github.com/matthewwithanm/python-markdownify) | HTML to Markdown | MIT |
| [Markdown](https://github.com/Python-Markdown/markdown) | Markdown to EPUB | BSD-3-Clause |
| [charset-normalizer](https://github.com/jawah/charset_normalizer) | old text encodings | MIT |
| [soundfile](https://github.com/bastibe/python-soundfile) | sound files | BSD-3-Clause |
| [numpy](https://github.com/numpy/numpy) | sound | BSD-3-Clause and others |

These bring a few small packages of their own.

## In the app on the website

The website hands these out to its visitors' browsers, unchanged, in its `lib/` folder. The
exact versions and addresses are in [kit/site.py](kit/site.py).

| What | Used for | Licence |
| --- | --- | --- |
| [wllama](https://github.com/ngxson/wllama) 4.1.0, which contains llama.cpp | running the translation model | MIT |
| [kokoro-js](https://github.com/hexgrad/kokoro/tree/main/kokoro.js) 1.2.1, which contains [transformers.js](https://github.com/huggingface/transformers.js) | running the voice | Apache-2.0 |
| [phonemizer.js](https://github.com/xenova/phonemizer.js), inside kokoro-js, which contains espeak-ng | pronunciation | Apache-2.0; **GPL-3.0** for espeak-ng |
| [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) | running the voice | MIT |
| [Pyodide](https://github.com/pyodide/pyodide) 314.0.8, which contains [Python](https://www.python.org) | running this kit's Python | MPL-2.0; PSF-2.0 for Python |
| lxml, pypdf, Markdown, markdownify, charset-normalizer, mobi, numpy | as above | as above; **GPL-3.0** for mobi |
| [Beautiful Soup](https://www.crummy.com/software/BeautifulSoup/), soupsieve, six, [loguru](https://github.com/Delgan/loguru) | needed by those | MIT |
| typing_extensions | needed by those | PSF-2.0 |

## What the GPL parts mean

This repository's code is MIT, which is compatible with the GPL. You can use, change and
share it freely. If you distribute it **together with** the GPL parts, such as in an
installer or a container image, that whole package has to follow the GPL.
This is a summary, not legal advice.

## Code in this repository

`kit/narrate/` is a changed copy of the `narrate` package,
[MIT](kit/narrate/LICENSE). Changed for books: money, times and roman numerals are read
properly, "in" after a number is no longer read as "inches", work is saved in small parts
so that it can resume, and long books are joined on disk instead of in memory.

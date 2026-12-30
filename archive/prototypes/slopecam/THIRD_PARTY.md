> **Historical research material.** AI-generated, unverified and unsuitable for operational use.

# What comes from others

| What | Where it is used | Licence, read on 24 December 2026 |
|---|---|---|
| [PyTrx](https://github.com/PennyHow/PyTrx), commit aa699f0 | `optical_match` is its `opticalMatch` without printing; `ncc_match` follows its `templateMatch` | MIT, text below |
| [ImGRAFT](https://github.com/grinsted/ImGRAFT), commit 03d9265 | orientation step in `Spectral.spectra`, rewritten in Python from `templatematch.m`, method OC | MIT-style, text below; asks to cite Messerli and Grinsted 2015, doi 10.5194/gi-4-23-2015 |
| OpenCV, NumPy, SciPy | installed, not copied | Apache 2.0, BSD, BSD (from memory) |
| [Suldenferner pictures](https://zenodo.org/records/1039841) | real test, not copied here | CC BY 4.0 by its record |
| [Grabengufer pictures](https://zenodo.org/records/14260180) | second real test, not copied here | CC BY 4.0 by its record |

The whole of PyTrx was not installed: its `templateMatch` calls `scipy.interpolate.interp2d`, which current SciPy no longer has, and its map projection part is not needed for a camera that only compares its own pictures.

## PyTrx
```
MIT License

Copyright (c) [2020] [Penelope How, Nicholas R. Hulton and Lynne Buie]

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## ImGRAFT
```

In addition to the formal licensing permissions below, I would greatly appreciate an acknowledgement. Preferably in the form of a citation and a link to the web-page.

Citation: Messerli, A. and Grinsted, A. (2015), Image GeoRectification And Feature Tracking toolbox: ImGRAFT, Geosci. Instrum. Method. Data Syst., 4, 23-34, doi:10.5194/gi-4-23-2015

If you are interested in contributing to the project then please send me an email. Also if you can provide relatively compact examples of its use in other circumstances then that would also be great.

-----------------------------------------------------------------------------------
The MIT License (MIT)

Copyright (c) 2014 Aslak Grinsted

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
-----------------------------------------------------------------------------------

```

"""Lê cada página com o OCR do macOS (Vision, local) e guarda as linhas."""

import json, sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor


def ler(f):
    import Vision, Quartz
    from Foundation import NSURL

    r = Vision.VNRecognizeTextRequest.alloc().init()
    r.setRecognitionLevel_(0)
    r.setRecognitionLanguages_(["pt-BR"])
    r.setUsesLanguageCorrection_(False)
    h = Vision.VNImageRequestHandler.alloc().initWithURL_options_(
        NSURL.fileURLWithPath_(str(f)), {}
    )
    h.performRequests_error_([r], None)
    return Path(f).stem, [o.topCandidates_(1)[0].string() for o in (r.results() or [])]


if __name__ == "__main__":
    p = Path(sys.argv[1])
    fs = sorted(str(f.resolve()) for f in p.glob("*.jpg"))
    with ProcessPoolExecutor(8) as ex:
        json.dump(dict(ex.map(ler, fs, chunksize=4)), open(p / "ocr.json", "w"), ensure_ascii=False)
    print(len(fs))

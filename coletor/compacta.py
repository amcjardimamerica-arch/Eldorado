"""Compacta PDF ao máximo sem perder página, texto nem leitura da imagem: experimenta as formas e fica com a menor que passa na conferência."""
import re, shutil, subprocess, tempfile
from pathlib import Path
def roda(*c, t=600):
    try: return subprocess.run([str(x) for x in c], capture_output=True, timeout=t)
    except subprocess.TimeoutExpired: return None
def paginas(p):
    r = roda("qpdf", "--show-npages", p, t=60); return int(r.stdout or 0) if r and r.stdout.strip().isdigit() else 0
def texto(p):
    r = roda("pdftotext", "-layout", p, "-", t=120); return (r.stdout if r else b"").decode("utf-8", "replace")
def gs(e, s, dpi, q, mono=300):
    im = f"<< /ColorImageDict << /QFactor {q} /Blend 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> /GrayImageDict << /QFactor {q} /Blend 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> /ColorACSImageDict << /QFactor {q} /Blend 1 /ColorTransform 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> /GrayACSImageDict << /QFactor {q} /Blend 1 /HSamples [2 1 1 2] /VSamples [2 1 1 2] >> >> setdistillerparams"
    roda("gs", "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6", "-dDetectDuplicateImages=true", "-dCompressFonts=true", "-dSubsetFonts=true", "-dDownsampleColorImages=true", "-dDownsampleGrayImages=true", "-dDownsampleMonoImages=true",
         f"-dColorImageResolution={dpi}", f"-dGrayImageResolution={dpi}", f"-dMonoImageResolution={mono}", "-dColorImageDownsampleThreshold=1.1", "-dGrayImageDownsampleThreshold=1.1", "-dColorImageDownsampleType=/Bicubic", "-dGrayImageDownsampleType=/Bicubic", f"-sOutputFile={s}", "-c", im, "-f", e); return s
def fecha(e, s):
    roda("qpdf", "--object-streams=generate", "--recompress-flate", "--compression-level=9", "--remove-unreferenced-resources=yes", "--warning-exit-0", e, s); return s
def compacta(orig, saida, dpi=130, q=0.9, medir=None):
    """Devolve dict com tamanhos, páginas, se a página é digitalizada, e o texto (lido da imagem quando o PDF não traz texto)."""
    orig = Path(orig); T = Path(tempfile.mkdtemp()); n = paginas(orig); t0 = texto(orig); lim = lambda t: len(re.sub(r"\s", "", t)); info = {"paginas": n, "original": orig.stat().st_size, "texto_original": lim(t0)}
    if not n:
        r = roda("gs", "-q", "-dNOPAUSE", "-dBATCH", "-sDEVICE=pdfwrite", f"-sOutputFile={T/'r.pdf'}", orig); orig = T / "r.pdf"; n = paginas(orig) if orig.exists() else 0; info["paginas"] = n
        if not n: info["erro"] = "não abre"; return info
    cand = {"sem perda": fecha(orig, T / "a.pdf"), "imagens": fecha(gs(orig, T / "b0.pdf", dpi, q), T / "b.pdf")}
    base = min((p for p in cand.values() if p.exists() and paginas(p) == n and lim(texto(p)) >= .97 * lim(t0)), key=lambda p: p.stat().st_size, default=orig)
    escaneado = lim(t0) < 80 * n; info["digitalizado"] = escaneado; final = base; t1 = t0
    if escaneado:
        r = roda("ocrmypdf", "-l", "por", "--skip-text", "--optimize", "0", "--output-type", "pdf", "--jobs", "2", "--tesseract-timeout", "90", "-q", base, T / "c0.pdf", t=1500)
        if (T / "c0.pdf").exists():
            c = fecha(T / "c0.pdf", T / "c.pdf")
            if c.exists() and paginas(c) == n: final = c; t1 = texto(c)
    if medir:
        for d, k in medir: p = fecha(gs(orig, T / f"m{d}.pdf", d, k), T / f"n{d}.pdf"); info[f"m{d}/{k}"] = p.stat().st_size if p.exists() else None
    shutil.copy(final, saida); info["final"] = Path(saida).stat().st_size; info["texto_final"] = lim(t1); shutil.rmtree(T); return info, t1

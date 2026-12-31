"""Membuat peta-proyek.svg dari repo publik terbaru. Tanpa library tambahan."""
import base64, html, json, math, os, urllib.request

USER = os.getenv("GH_USER", "karenarchives")
MAKS = 12  # jumlah repo terbaru yang ditampilkan
DEVICON = "https://cdn.jsdelivr.net/gh/devicons/devicon@v2.16.0/icons/{0}/{0}-original.svg"
LOGO = {  # bahasa GitHub: (nama devicon, warna)
    "JavaScript": ("javascript", "#f1e05a"), "TypeScript": ("typescript", "#3178c6"),
    "Python": ("python", "#3572A5"), "HTML": ("html5", "#e34c26"),
    "CSS": ("css3", "#8a63d2"), "PHP": ("php", "#777bb4"), "Go": ("go", "#00ADD8"),
    "Java": ("java", "#b07219"), "C": ("c", "#8b949e"), "C++": ("cplusplus", "#f34b7d"),
    "C#": ("csharp", "#2ea44f"), "Rust": ("rust", "#dea584"), "Shell": ("bash", "#89e051"),
    "Vue": ("vuejs", "#41b883"), "Svelte": ("svelte", "#ff3e00"),
    "Kotlin": ("kotlin", "#A97BFF"), "Dart": ("dart", "#00B4AB"),
}


def ambil(url):
    head = {"User-Agent": "peta-proyek"}
    token = os.getenv("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        head["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r:
        return r.read(), r.headers.get_content_type()


def data_uri(url):
    # Gambar ditanam di dalam SVG, karena GitHub memblokir gambar luar di SVG
    try:
        isi, tipe = ambil(url)
        return f"data:{tipe};base64,{base64.b64encode(isi).decode()}"
    except Exception as e:
        print("Gagal memuat", url, e)
        return None


def daftar_repo():
    isi, _ = ambil(f"https://api.github.com/users/{USER}/repos?per_page=100&sort=pushed")
    repo = [r for r in json.loads(isi)
            if not r["fork"] and r["name"].lower() != USER.lower()]
    return sorted(repo, key=lambda r: r["pushed_at"] or "", reverse=True)[:MAKS]


def buat_svg(repo):
    W, H, cx, cy = 900, 690, 450, 370
    n = max(len(repo), 1)
    titik = []
    for i, r in enumerate(repo):
        a = -math.pi / 2 + 2 * math.pi * i / n
        titik.append((cx + 340 * math.cos(a), cy + 230 * math.sin(a),
                      min(24 + 3 * math.sqrt(r["stargazers_count"]), 36), r))

    s = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" '
         'font-family="Segoe UI, Ubuntu, sans-serif">',
         f'<rect width="{W}" height="{H}" rx="16" fill="#282a36"/>',
         '<text x="32" y="44" font-size="24" font-weight="700" fill="#f8f8f2">Peta proyek Karen</text>',
         '<text x="32" y="68" font-size="13" fill="#a9b1d6">Repo yang terakhir dikerjakan. '
         'Garis lengkung menghubungkan bahasa yang sama.</text>']

    for x, y, _, _r in titik:
        s.append(f'<path d="M{cx} {cy}L{x:.0f} {y:.0f}" stroke="#44475a" stroke-width="1.5"/>')

    terakhir = {}
    for x, y, _, r in titik:
        b = r["language"]
        if b in terakhir:
            px, py = terakhir[b]
            qx, qy = (x + px + cx) / 3, (y + py + cy) / 3
            s.append(f'<path d="M{px:.0f} {py:.0f}Q{qx:.0f} {qy:.0f} {x:.0f} {y:.0f}" fill="none" '
                     f'stroke="{LOGO.get(b, ("", "#6272a4"))[1]}" stroke-width="2" opacity=".7"/>')
        if b:
            terakhir[b] = (x, y)

    cache = {}
    for x, y, rad, r in titik:
        bahasa = r["language"]
        nama_icon, warna = LOGO.get(bahasa, (None, "#6272a4"))
        if nama_icon and nama_icon not in cache:
            cache[nama_icon] = data_uri(DEVICON.format(nama_icon))
        logo = cache.get(nama_icon)
        nama = r["name"] if len(r["name"]) <= 20 else r["name"][:19] + "…"
        s.append(f'<a href="{html.escape(r["html_url"])}">'
                 f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad:.0f}" fill="#f8f8f2" '
                 f'stroke="{warna}" stroke-width="4"/>')
        if logo:
            u = rad * 1.25
            s.append(f'<image href="{logo}" x="{x-u/2:.0f}" y="{y-u/2:.0f}" width="{u:.0f}" height="{u:.0f}"/>')
        else:
            s.append(f'<text x="{x:.0f}" y="{y+5:.0f}" text-anchor="middle" font-size="14" '
                     f'font-weight="700" fill="#282a36">{html.escape((bahasa or "?")[:3])}</text>')
        s.append(f'<text x="{x:.0f}" y="{y+rad+19:.0f}" text-anchor="middle" font-size="13" '
                 f'font-weight="600" fill="#f8f8f2">{html.escape(nama)}</text>'
                 f'<text x="{x:.0f}" y="{y+rad+35:.0f}" text-anchor="middle" font-size="11" '
                 f'fill="#a9b1d6">★ {r["stargazers_count"]}</text></a>')

    foto = data_uri(f"https://github.com/{USER}.png?size=160")
    s.append(f'<circle cx="{cx}" cy="{cy}" r="56" fill="#bd93f9"/>')
    if foto:
        s.append(f'<clipPath id="f"><circle cx="{cx}" cy="{cy}" r="52"/></clipPath>'
                 f'<image href="{foto}" x="{cx-52}" y="{cy-52}" width="104" height="104" clip-path="url(#f)"/>')
    s.append("</svg>")
    return "\n".join(s)


if __name__ == "__main__":
    svg = buat_svg(daftar_repo())
    with open("peta-proyek.svg", "w", encoding="utf-8") as f:
        f.write(svg)

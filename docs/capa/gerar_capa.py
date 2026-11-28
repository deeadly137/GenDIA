"""Gera capa.svg (e capa.png via rsvg-convert) do GenDIA. Cores = tokens de frontend/src/styles/variables.css.
Estilo: fundo creme (--ambar-25), fita grande em lima cortada pelas bordas, texto escuro à esquerda."""
import subprocess, pathlib

W, H = 1920, 1080
LIMA, AZUL, AMARELO, CREME, TINTA = "#b6e000", "#1769b5", "#ffe600", "#fffbe8", "#101010"

svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Raleway, 'Noto Sans', Arial, sans-serif">
<rect width="{W}" height="{H}" fill="{CREME}"/>

<!-- caixa amarela translúcida atrás dos laços (não alcança o texto) -->
<rect x="940" y="0" width="980" height="{H}" fill="{AMARELO}" fill-opacity="0.35"/>

<!-- fita principal: laço grande que ecoa o símbolo de infinito, saindo pelas bordas -->
<path d="M1020 1260 C1060 900 1180 760 1420 700 C1740 620 1900 420 1760 240 C1620 60 1260 110 1250 360 C1240 600 1560 700 2060 560"
      fill="none" stroke="{LIMA}" stroke-width="170" stroke-linejoin="round"/>
<!-- fita fina azul e blob amarelo, ritmo das inspirações -->
<path d="M1480 -40 C1540 120 1700 120 1760 -40" fill="none" stroke="{AZUL}" stroke-width="46"/>
<ellipse cx="1650" cy="960" rx="150" ry="74" fill="{AMARELO}" transform="rotate(-24 1650 960)"/>

<!-- logo pequena (mesmo desenho de frontend/src/main.js, viewBox 64x32) -->
<g transform="translate(140 96) scale(2.6)" fill="none">
  <g stroke="{LIMA}" stroke-width="2.2"><path d="M10 6.2V25.8M16 5.6V26.4M22 7.4V24.6"/></g>
  <g stroke="#e6cf00" stroke-width="2.2"><path d="M54 6.2V25.8M48 5.6V26.4M42 7.4V24.6"/></g>
  <path d="M32 16C22 2 4 2 4 16C4 30 22 30 32 16C42 2 60 2 60 16C60 30 42 30 32 16Z" stroke="{AZUL}" stroke-width="3" stroke-linejoin="round"/>
</g>

<text x="132" y="448" font-size="200" font-weight="800" letter-spacing="-6">
  <tspan fill="{LIMA}">Gen</tspan><tspan fill="{AZUL}">D</tspan><tspan fill="{AMARELO}">I</tspan><tspan fill="{LIMA}">A</tspan>
</text>

<g font-size="44" font-weight="700" fill="{TINTA}" letter-spacing="-1">
  <text x="140" y="548">Triagem de variantes de</text>
  <text x="140" y="604">significado incerto (VUS)</text>
  <text x="140" y="660">na identificação de doenças</text>
  <text x="140" y="716">genéticas, com filtro</text>
  <text x="140" y="772">populacional brasileiro.</text>
</g>

<g stroke="{TINTA}" stroke-width="3" fill="none" stroke-linecap="round" stroke-linejoin="round"><path d="M140 860H220M200 842L220 860L200 878"/></g>
<g font-size="26" font-weight="600" fill="{TINTA}">
  <text x="270" y="852">Diabetes MODY, fibrose cística,</text>
  <text x="270" y="888">doença falciforme e outras.</text>
</g>

<text x="140" y="1010" font-size="22" font-weight="700" fill="{TINTA}" letter-spacing="6">HACK IA BRASIL 2026</text>
</svg>'''

pasta = pathlib.Path(__file__).parent
(pasta / "capa.svg").write_text(svg, encoding="utf-8")
subprocess.run(["rsvg-convert", "-w", str(W), "-h", str(H), "-o", str(pasta / "capa.png"), str(pasta / "capa.svg")], check=True)

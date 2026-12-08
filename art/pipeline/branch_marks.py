"""Branch marks: 30 bold emblems (64x64 SVG), two colours on the defenders' blue shield. Usage: python3 art/pipeline/branch_marks.py public/art/branches"""
import os, sys, math
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
W, B = '#efe9d8', '#d6a93a'  # off-white, brass
def shield(inner):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="64" height="64">
<defs><clipPath id="s"><path d="M8 7h48v22c0 14-10 23-24 29C18 52 8 43 8 29z"/></clipPath></defs>
<path d="M6 5h52v24c0 15-11 25-26 31C17 54 6 44 6 29z" fill="#1d3a6b"/>
<g fill="{W}" stroke="none" clip-path="url(#s)">{inner}</g>
<path d="M6 5h52v24c0 15-11 25-26 31C17 54 6 44 6 29z" fill="none" stroke="{B}" stroke-width="3.5" stroke-linejoin="round"/></svg>'''
def arrow(x1,y1,x2,y2,w=3.2,head=7,c=W):
    a=math.atan2(y2-y1,x2-x1); hx=x2-head*math.cos(a); hy=y2-head*math.sin(a)
    p1=(hx+head*0.55*math.cos(a+math.pi/2),hy+head*0.55*math.sin(a+math.pi/2)); p2=(hx+head*0.55*math.cos(a-math.pi/2),hy+head*0.55*math.sin(a-math.pi/2))
    return f'<line x1="{x1}" y1="{y1}" x2="{hx:.1f}" y2="{hy:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round"/><path d="M{x2} {y2}L{p1[0]:.1f} {p1[1]:.1f}L{p2[0]:.1f} {p2[1]:.1f}z" fill="{c}"/>'
def flame(cx,base,h,w,c=W):
    return f'<path d="M{cx} {base-h}C{cx+w*0.2} {base-h*0.6} {cx+w*0.6} {base-h*0.5} {cx+w*0.5} {base-h*0.15}C{cx+w*0.45} {base} {cx-w*0.45} {base} {cx-w*0.5} {base-h*0.15}C{cx-w*0.55} {base-h*0.45} {cx-w*0.1} {base-h*0.55} {cx} {base-h}z" fill="{c}"/>'
def bee(x,y,s=1,c=W):
    return f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="0" rx="4" ry="2.6" fill="{c}"/><ellipse cx="-1" cy="-3" rx="2.4" ry="1.6" fill="{B}"/><ellipse cx="1.6" cy="-3" rx="2.4" ry="1.6" fill="{B}"/></g>'
def rocket(x,y,s=1,c=W):
    return f'<g transform="translate({x} {y}) scale({s})"><path d="M0 -9L2.6 -4V5H-2.6V-4z" fill="{c}"/><path d="M-2.6 2L-5 7H-2.6zM2.6 2L5 7H2.6z" fill="{B}"/></g>'
M = {}
# crossbow
M['crossbow-0'] = ''.join(arrow(18+i*7, 14+(i%2)*4, 14+i*7, 40+(i%2)*4, 2.4, 5) for i in range(5))
M['crossbow-1'] = f'<rect x="30" y="12" width="7" height="34" fill="{B}" transform="rotate(8 33 29)"/>' + arrow(12,29,50,29,3.6,9)
# scorpion
M['scorpion-0'] = f'<ellipse cx="32" cy="17" rx="11" ry="5" fill="{B}"/>' + arrow(32,48,32,25,3.6,8)
M['scorpion-1'] = f'<rect x="12" y="42" width="40" height="3" fill="{B}"/><path d="M20 26h10v10h8v5H20z" fill="{W}"/>' + arrow(46,12,33,44,3.2,7)
# zis3
M['zis3-0'] = f'<circle cx="32" cy="29" r="15" fill="none" stroke="{W}" stroke-width="3"/><line x1="32" y1="10" x2="32" y2="48" stroke="{W}" stroke-width="2"/><line x1="13" y1="29" x2="51" y2="29" stroke="{W}" stroke-width="2"/><path d="M38 9L30 26h6l-5 15 12-19h-6z" fill="{B}"/>'
M['zis3-1'] = f'<path d="M24 46V26c0-9 4-15 8-15s8 6 8 15v20z" fill="{W}"/><rect x="22" y="42" width="20" height="5" fill="{B}"/>'
# howitzer
M['howitzer-0'] = f'<circle cx="32" cy="30" r="4" fill="{B}"/>' + ''.join(f'<circle cx="{32+15*math.cos(a):.1f}" cy="{30+15*math.sin(a):.1f}" r="2.6"/>' for a in [i*math.pi/4 for i in range(8)]) + ''.join(f'<circle cx="{32+9*math.cos(a):.1f}" cy="{30+9*math.sin(a):.1f}" r="1.8"/>' for a in [i*math.pi/4+0.4 for i in range(8)])
M['howitzer-1'] = f'<path d="M27 12h10v22l-5 12-5-12z" fill="{W}"/><path d="M27 14l-5-3v8l5 2zM37 14l5-3v8l-5 2z" fill="{B}"/><rect x="18" y="48" width="28" height="3" fill="{B}"/>'
# greekfire
M['greekfire-0'] = ''.join(flame(17+i*10, 44, 22 if i%2 else 17, 10) for i in range(4))
M['greekfire-1'] = f'<path d="M12 34C24 30 40 27 54 22C42 31 28 36 12 38z" fill="{W}"/><circle cx="12" cy="36" r="4" fill="{B}"/>'
# trebuchet
M['trebuchet-0'] = ''.join(f'<circle cx="{x}" cy="{y}" r="5.5"/>' for x,y in [(21,20),(37,16),(29,34)]) + ''.join(f'<line x1="{x}" y1="{y-12}" x2="{x}" y2="{y-7}" stroke="{B}" stroke-width="2"/>' for x,y in [(21,20),(37,16),(29,34)])
M['trebuchet-1'] = f'<circle cx="32" cy="26" r="12"/><path d="M14 46l6-6M50 46l-6-6M32 48v-7" stroke="{B}" stroke-width="3" stroke-linecap="round"/>'
# railgun
M['railgun-0'] = f'<rect x="10" y="28" width="44" height="3.5" fill="{B}"/>' + ''.join(f'<rect x="{x}" y="22" width="5" height="15"/>' for x in (20,30,40)) 
M['railgun-1'] = f'<circle cx="32" cy="29" r="15" fill="none" stroke="{B}" stroke-width="3.5"/><path d="M35 14L25 31h7l-4 15 12-20h-7z" fill="{W}"/>'
# zadnoper
M['zadnoper-0'] = ''.join(f'<rect x="{x}" y="30" width="5" height="12" rx="2" fill="{W if i<3 else B}"/>' for i,x in enumerate((14,24,34,44))) + arrow(18,14,46,28,2.8,7)
M['zadnoper-1'] = arrow(14,46,50,14,3,9) + arrow(50,46,14,14,3,9)
# flasher
M['flasher-0'] = f'<circle cx="16" cy="44" r="5" fill="{B}"/>' + ''.join(f'<line x1="16" y1="44" x2="{16+34*math.cos(a):.1f}" y2="{44+34*math.sin(a):.1f}" stroke="{W}" stroke-width="3" stroke-linecap="round"/>' for a in [-math.pi/2+i*math.pi/10 for i in range(6)])
M['flasher-1'] = f'<circle cx="14" cy="44" r="5" fill="{B}"/><path d="M14 44L52 12L48 9z" fill="{W}"/>'
# rockets
M['rockets-0'] = ''.join(rocket(x,y,0.95) for x,y in [(20,24),(32,20),(44,24),(26,40),(38,40)])
M['rockets-1'] = f'<path d="M32 10C40 16 40 24 39 30H25C24 24 24 16 32 10z" fill="{W}"/><rect x="27" y="30" width="10" height="10" fill="{W}"/><path d="M27 34l-6 9h6zM37 34l6 9h-6z" fill="{B}"/>'
# tarkan
M['tarkan-0'] = ''.join(f'<circle cx="{x}" cy="{y}" r="6"/>' for x,y in [(22,22),(42,22),(32,38)])
M['tarkan-1'] = f'<circle cx="44" cy="22" r="7"/><path d="M12 42L38 25L40 29z" fill="{B}"/>'
# ricochet
M['ricochet-0'] = f'<path d="M10 40L22 20L34 40L46 20" fill="none" stroke="{B}" stroke-width="2.5" stroke-dasharray="4 3"/><ellipse cx="50" cy="17" rx="6" ry="3.5"/>'
M['ricochet-1'] = f'<ellipse cx="32" cy="30" rx="17" ry="8"/><ellipse cx="32" cy="27" rx="17" ry="8" fill="{B}"/><ellipse cx="32" cy="27" rx="5" ry="2.4" fill="#1d3a6b"/>'
# glass
M['glass-0'] = f'<ellipse cx="22" cy="28" rx="5" ry="14" fill="none" stroke="{B}" stroke-width="3"/><path d="M8 16L22 18L46 30L22 40L8 42z" fill="{W}" opacity="0.9"/><circle cx="46" cy="30" r="3.5" fill="{B}"/>'
M['glass-1'] = f'<ellipse cx="22" cy="29" rx="5" ry="14" fill="none" stroke="{B}" stroke-width="3"/><path d="M24 26L50 14L51 18L25 29zM24 32L50 44L51 40L25 29z" fill="{W}"/>'
# harpoon
M['harpoon-0'] = f'<path d="M14 24h22" stroke="{W}" stroke-width="3.5"/><path d="M36 17l12 7-12 7z" fill="{W}"/><path d="M14 24C10 30 16 36 12 44" fill="none" stroke="{B}" stroke-width="2.5"/>' + arrow(42,40,22,40,2.5,6,B)
M['harpoon-1'] = f'<path d="M32 22C26 34 14 38 10 34C16 32 22 30 28 24zM32 22C38 34 50 38 54 34C48 32 42 30 36 24z" fill="{W}"/><rect x="30" y="20" width="4" height="26" fill="{W}"/><path d="M26 12l6-6 6 6-6 2z" fill="{B}"/>'
# bees
M['bees-0'] = ''.join(bee(x,y,0.95) for x,y in [(18,22),(32,18),(46,22),(25,35),(39,35),(32,46)])
M['bees-1'] = f'<path d="M24 14h16l-8 34z" fill="{W}"/><ellipse cx="32" cy="16" rx="10" ry="4" fill="{B}"/>'
for k,v in M.items():
    open(os.path.join(OUT,f'{k}.svg'),'w').write(shield(v))
print(len(M))

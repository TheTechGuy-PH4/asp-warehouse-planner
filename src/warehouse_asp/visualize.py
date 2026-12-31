"""Self-contained browser replay generated only from independently checked states."""

import html
import json


def viewer(instance, replay):
    payload = (
        json.dumps(
            {
                "width": max(x for x, y in instance.cells),
                "height": max(y for x, y in instance.cells),
                "highways": sorted(instance.highways),
                "stations": [
                    {"id": k, "x": x, "y": y} for k, (x, y) in instance.stations.items()
                ],
                "replay": replay,
            }
        )
        .replace("<", "\\u003c")
        .replace("&", "\\u0026")
    )
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Warehouse plan replay</title>
<style>body{margin:0;background:#fff;color:#142335;font:17px system-ui,sans-serif}main{max-width:1000px;margin:auto;padding:24px}h1{font-size:1.8rem}p{line-height:1.5}.layout{display:grid;grid-template-columns:1fr 1fr;gap:24px}svg{width:100%;max-height:65vh}button,input{font:inherit;padding:8px}input{width:65%}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#f2f5f8;padding:12px;font-size:14px}.legend{font-size:14px}@media(max-width:650px){.layout{grid-template-columns:1fr}}text{font:14px system-ui;fill:#142335}</style>
<main><p>MotherLand Technologies · Symbolic planning</p><h1>Warehouse plan replay</h1>
<p>Robots collect shelves and deliver their products to assigned stations. A time step can contain actions by several robots. This view displays checked discrete states, not a physical robot simulation.</p>
<div class="layout"><section><svg id="scene" role="img" aria-label="Warehouse state"></svg><p class="legend">Blue circles: robots · amber squares: shelves · pale gray: highways · station labels: delivery destinations. The top row has y = 1.</p></section>
<section><label for="step">Time step <output id="number"></output></label><p><button id="play">Play</button> <input id="step" type="range" min="0" value="0"></p><div id="details"></div></section></div></main>
<script id="data" type="application/json">"""
        + payload
        + r"""</script><script>
'use strict';const d=JSON.parse(document.getElementById('data').textContent),s=document.getElementById('scene'),slider=document.getElementById('step');let timer=null;
const ns='http://www.w3.org/2000/svg';function add(tag,attrs,text){let e=document.createElementNS(ns,tag);for(const[k,v]of Object.entries(attrs))e.setAttribute(k,v);if(text!==undefined)e.textContent=text;s.appendChild(e);}
slider.max=d.replay.frames.length-1;s.setAttribute('viewBox',`0 0 ${d.width*100} ${d.height*100}`);
function draw(){const f=d.replay.frames[Number(slider.value)];s.replaceChildren();for(let y=1;y<=d.height;y++)for(let x=1;x<=d.width;x++)add('rect',{x:(x-1)*100,y:(y-1)*100,width:100,height:100,fill:d.highways.some(p=>p[0]===x&&p[1]===y)?'#edf0f4':'#fff',stroke:'#a4afbd'});
for(const p of d.stations)add('text',{x:(p.x-1)*100+5,y:(p.y-1)*100+16},`Station ${p.id}`);
for(const p of f.shelves){add('rect',{x:(p.x-1)*100+20,y:(p.y-1)*100+25,width:60,height:60,rx:4,fill:'#f8ce78',stroke:'#996400'});add('text',{x:(p.x-1)*100+23,y:(p.y-1)*100+80},`S ${p.id}`);}
for(const p of f.robots){add('circle',{cx:(p.x-1)*100+50,cy:(p.y-1)*100+48,r:22,fill:'#5dbce8',stroke:'#145b86'});add('text',{'text-anchor':'middle',x:(p.x-1)*100+50,y:(p.y-1)*100+52},`R ${p.id}`);}
document.getElementById('number').textContent=`${f.step} / ${d.replay.makespan_steps}`;const box=document.getElementById('details');box.replaceChildren();for(const [title,text]of [['Actions at this step',f.actions.join('\n')||'No action'],['Units still needed',f.remaining.map(p=>`Order ${p.order}, product ${p.product}: ${p.units}`).join('\n')||'No orders'],['Shelf inventory',f.stock.map(p=>`Shelf ${p.shelf}, product ${p.product}: ${p.units}`).join('\n')||'No stock']]){let h=document.createElement('h2');h.textContent=title;box.appendChild(h);let pre=document.createElement('pre');pre.textContent=text;box.appendChild(pre);}}
function stop(){clearInterval(timer);timer=null;document.getElementById('play').textContent='Play';}slider.addEventListener('input',()=>{stop();draw();});document.getElementById('play').addEventListener('click',()=>{if(timer){stop();return;}if(Number(slider.value)===Number(slider.max))slider.value=0;document.getElementById('play').textContent='Pause';timer=setInterval(()=>{slider.value=Number(slider.value)+1;draw();if(Number(slider.value)===Number(slider.max))stop();},650);draw();});draw();</script></html>"""
    )


def snapshot(instance, frame):
    """Accessible static SVG, suitable for a README without JavaScript."""
    width = max(x for x, y in instance.cells) * 100
    height = max(y for x, y in instance.cells) * 100
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" role="img"><title>Warehouse checked state at step {frame["step"]}</title>'
    ]
    for x, y in sorted(instance.cells):
        color = "#edf0f4" if (x, y) in instance.highways else "#ffffff"
        parts.append(
            f'<rect x="{(x-1)*100}" y="{(y-1)*100}" width="100" height="100" fill="{color}" stroke="#a4afbd"/>'
        )
    for k, (x, y) in instance.stations.items():
        parts.append(
            f'<text x="{(x-1)*100+4}" y="{(y-1)*100+16}" font-size="12">Station {html.escape(k)}</text>'
        )
    for p in frame["shelves"]:
        x, y = p["x"], p["y"]
        parts.append(
            f'<rect x="{(x-1)*100+20}" y="{(y-1)*100+25}" width="60" height="60" fill="#f8ce78" stroke="#996400"/><text x="{(x-1)*100+23}" y="{(y-1)*100+80}" font-size="13">S {html.escape(p["id"])}</text>'
        )
    for p in frame["robots"]:
        x, y = p["x"], p["y"]
        parts.append(
            f'<circle cx="{(x-1)*100+50}" cy="{(y-1)*100+48}" r="22" fill="#5dbce8" stroke="#145b86"/><text x="{(x-1)*100+50}" y="{(y-1)*100+52}" text-anchor="middle" font-size="13">R {html.escape(p["id"])}</text>'
        )
    return "\n".join(parts + ["</svg>"]) + "\n"

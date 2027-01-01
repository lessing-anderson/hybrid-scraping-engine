"use strict";
const $ = id => document.getElementById(id);
const graph = JSON.parse($("dataset").textContent);
const nodes = new Map(graph.nodes.map(n => [n.id, n]));
const labels = {visited:"Successful", failed:"Failed", discovered:"No visit recorded"};
const colors = {visited:"#09866d", failed:"#cf434a", discovered:"#8192a8"};
const children = new Map(graph.nodes.map(n => [n.id, []]));
const parent = new Map();
for (const {source,target} of graph.edges) {
    children.get(source).push(target);
    parent.set(target, source);
}
const roots = graph.nodes.filter(n => !parent.has(n.id));
const seed = roots.find(n => n.discovery.depth === 0) || roots[0];
const path = n => n.discovery.url.replace(/^https?:\/\/[^/]+/, "") || "/";
const title = n => n.discovery.link_text || n.visit?.title || path(n);
const compact = n => {
    if (n.discovery.depth === 0) return new URL(n.discovery.url).hostname;
    const text = title(n).split(" AKA ")[0].replace(/\s+/g, " ").trim();
    return text.length > 27 ? text.slice(0, 26) + "…" : text;
};
function element(tag, text, cls="") {
    const el = document.createElement(tag);
    el.textContent = text;
    el.className = cls;
    return el;
}
function dot(n) {
    const mark = element("i", "", "dot");
    mark.style.setProperty("--dot", colors[n.status]);
    return mark;
}
const host = new URL(seed.discovery.url).hostname;
$("site").textContent = host;
document.title = host + " · Discovery map";
$("run").textContent = "RUN " + graph.run;
if (graph.unresolved) document.querySelector(".hint").append(" · Unresolved sources: " + graph.unresolved);
for (const [key, label] of Object.entries({total:"Discovered", ...labels})) {
    const group = element("div","","metric");
    const text = element("span", label);
    if (key !== "total") text.prepend(dot({status:key}));
    const count = graph.nodes.filter(n => key === "total" || n.status === key).length;
    group.append(element("strong", count),text);
    $("stats").append(group);
}
for (const depth of [...new Set(graph.nodes.map(n=>n.discovery.depth))].sort((a,b)=>a-b)) {
    $("depth").add(new Option("Depth "+depth,depth));
}
if (!window.cytoscape || !window.dagre || !cytoscape("layout","dagre")) {
    $("empty").hidden=false;
    $("empty").textContent="Could not load the map. Connect to jsDelivr and reload.";
    for (const n of graph.nodes) $("panel").append(element("p",n.discovery.url,"url"));
    throw new Error("Map libraries unavailable");
}
const cy = cytoscape({
    container:$("canvas"), elements:[], layout:{name:"preset"}, minZoom:0.01,maxZoom:2.2,
    autoungrabify:true, boxSelectionEnabled:false, userPanningEnabled:true,
    style:[
      {selector:"node",style:{
        shape:"round-rectangle",width:210,height:60,"background-color":"white",
        "border-width":2,"border-color":"data(color)",label:"data(label)",
        "font-family":"Segoe UI, Arial","font-size":12,"font-weight":550,
        "text-valign":"center","text-halign":"center","text-wrap":"wrap",
        "line-height":1.5,color:"#263c54","overlay-opacity":0
      }},
      {selector:"edge",style:{"curve-style":"bezier","target-arrow-shape":"triangle",
       "target-arrow-color":"#9cb0c5","line-color":"#b5c5d6",width:1.6}},
      {selector:".context",style:{opacity:0.55}},
      {selector:"node:selected",style:{"background-color":"#143859",color:"#fff","border-width":3,opacity:1}},
      {selector:".path",style:{"line-color":"#1671cf","target-arrow-color":"#1671cf",width:2.6}}
    ]
});
let selected=seed.id, matches=[], shown=new Set(), expanded=new Set(), mode="details";
const filtering=()=>Boolean($("query").value.trim() || $("status").value || $("depth").value);
const initial = new Set();
function overview() {
    expanded.clear();
    initial.clear();
    for (const n of graph.nodes) if (n.visit || children.get(n.id).length) {
        for(let id=n.id;id && !initial.has(id);id=parent.get(id)) initial.add(id);
    }
}
function computeView() {
    const query=$("query").value.trim().toLowerCase();
    matches=graph.nodes.filter(n=>
        (!$("status").value || n.status===$("status").value) &&
        (!$("depth").value || String(n.discovery.depth)===$("depth").value) &&
        [n.discovery.url,n.discovery.link_text,n.visit?.title].some(v=>v?.toLowerCase().includes(query))
    );
    shown=new Set();
    if (filtering()) {
        for (const n of matches) {
            for(let id=n.id;id && !shown.has(id);id=parent.get(id)) shown.add(id);
        }
    } else {
        const stack=roots.map(n=>n.id);
        while (stack.length) {
            const id=stack.pop();
            shown.add(id);
            for (const child of children.get(id)) {
                if (expanded.has(id) || initial.has(child)) stack.push(child);
            }
        }
    }
}
function fit() {
    if (!cy.nodes().length) return;
    cy.fit(35);
    if(cy.zoom()>1.15) { cy.zoom(1.15);cy.center(); }
}
function draw(focus=false) {
    computeView();
    if (!shown.has(selected)) selected=filtering()? matches[0]?.id : [...shown][0];
    const hits=new Set(matches.map(n=>n.id));
    const elements=[];
    for(const id of shown) {
        const n=nodes.get(id), list=children.get(id);
        const hidden=list.filter(x=>!shown.has(x)).length;
        const line=[n.discovery.depth===0?"Seed":"D"+n.discovery.depth,
            n.visit?.http_status || labels[n.status],hidden?"+"+hidden+" hidden":""].filter(Boolean).join("   ·   ");
        elements.push({data:{id,label:compact(n)+"\n"+line,color:colors[n.status]},classes:hits.has(id)?"":"context"});
    }
    for(const edge of graph.edges) if(shown.has(edge.target)) elements.push({data:{...edge}});
    cy.elements().remove();
    cy.add(elements);
    $("empty").hidden=shown.size!==0;
    if (shown.size) {
        cy.layout({name:"dagre",rankDir:"LR",nodeSep:16,rankSep:80,fit:false,animate:false}).run();
        fit();
        if(focus || cy.zoom()<0.63) {
            cy.zoom(0.9);
            cy.center(cy.$id(selected));
        }
    }
    $("count").textContent=filtering()?matches.length+" matches · "+shown.size+" with paths":shown.size+" of "+nodes.size+" nodes";
    $("expand").disabled=$("collapse").disabled=filtering();
    highlight();
    panel();
}
function highlight() {
    cy.elements().removeClass("path");
    cy.nodes().unselect();
    if(!selected)return;
    cy.$id(selected).select();
    cy.$id(selected).predecessors().edges().addClass("path");
}
function choose(id,center=false) {
    selected=id;
    mode="details";
    if(!shown.has(id)) {
        for(let p=parent.get(id);p;p=parent.get(p)) expanded.add(p);
        draw(true);
    } else {
        highlight();
        if(center) {cy.zoom(1);cy.center(cy.$id(id));}
        panel();
    }
}
function entry(id) {
    const n=nodes.get(id), row=element("button",title(n),"row");
    row.prepend(dot(n));
    row.append(element("small",path(n)));
    row.onclick=()=>choose(id,true);
    return row;
}
function panel() {
    const p=$("panel");
    p.replaceChildren();
    p.scrollTop=0;
    for(const id of ["details","list"]) $(id).classList.toggle("active",id===mode);
    if(!selected) {p.append("Try a different search or filter.");return;}
    if(mode==="list") {
        for(const n of matches) p.append(entry(n.id));
        return;
    }
    const n=nodes.get(selected), d=n.discovery, v=n.visit, kids=children.get(n.id);
    p.append(element("span", labels[n.status]+(v?.http_status?" · "+v.http_status:""),"badge "+n.status),
        element("h2",title(n)),element("div",d.url,"url"));
    if(kids.length && !filtering()) {
        const hidden=kids.filter(id=>!shown.has(id)).length;
        const toggle=element("button",hidden ? "Show hidden links ("+hidden+")" : "Collapse branch","primary");
        toggle.onclick=()=>{
            if(hidden) expanded.add(n.id);
            else {
                expanded.delete(n.id);
                for(const child of kids) initial.delete(child);
            }
            draw(true);
        };
        p.append(toggle);
    }
    const dl=element("dl","");
    for(const [key,value] of Object.entries({
        "Depth":d.depth,"First source":d.source_url || "Seed URL","Discovered (UTC)":d.discovered_at,
        "Page title":v?.title,"Final URL":v?.final_url,"Content type":v?.content_type,
        "Method":v?.fetch_method,"Visit (UTC)":v?.fetched_at,"Error":v?.error_type
    })) if(value!=null) dl.append(element("dt",key),element("dd",value));
    p.append(dl);
    if(parent.has(n.id)) p.append(element("div","Parent","eyebrow"),entry(parent.get(n.id)));
    const available=kids.filter(id=>!filtering() || shown.has(id));
    if(available.length)p.append(element("div","Children · "+available.length,"eyebrow"));
    for(const id of available) p.append(entry(id));
}
cy.on("tap","node",e=>choose(e.target.id()));
for (const id of ["details","list"]) $(id).onclick=()=>{mode=id;panel();};
for(const id of ["query","status","depth"]) $(id).oninput=()=>{
    selected=null;mode=filtering()?"list":"details";draw();
};
$("expand").onclick=()=>{initial.clear();expanded=new Set(nodes.keys());draw();fit();};
$("collapse").onclick=()=>{initial.clear();expanded.clear();selected=seed.id;mode="details";draw();};
$("fit").onclick=fit;
for(const [id,factor] of [["plus",1.3],["minus",1/1.3]]) $(id).onclick=()=>cy.zoom({
    level:cy.zoom()*factor,renderedPosition:{x:cy.width()/2,y:cy.height()/2}
});
$("reset").onclick=()=>{
    for(const id of ["query","status","depth"])$(id).value="";
    selected=seed.id;mode="details";overview();draw();
};
overview();
draw();

import { useEffect, useRef, useState } from 'react';
import { ZoomIn, ZoomOut, Maximize, RotateCcw, MousePointer2, Hand, Ruler, ScanLine, Pentagon, Eye, EyeOff, Tag, MapPin, Move, Check, X } from 'lucide-react';
import type { Item, Sheet, Point, Mode, Geometry } from './types';
import { colors, points } from './types';

interface Props {sheet:Sheet;items:Item[];selected:Item|undefined;onSelect:(id:string)=>void;mode:Mode;setMode:(v:Mode)=>void;onGeometry:(g:Geometry,mode:Mode)=>void;}
export default function DrawingViewer({sheet,items,selected,onSelect,mode,setMode,onGeometry}:Props){
  const host=useRef<HTMLDivElement>(null),svg=useRef<SVGSVGElement>(null);
  const [size,setSize]=useState({w:800,h:650});
  const [zoom,setZoom]=useState(1),[pan,setPan]=useState({x:0,y:0});
  const [highlights,setHighlights]=useState(true),[labels,setLabels]=useState(false),[flags,setFlags]=useState(false);
  const [draft,setDraft]=useState<Point[]>([]),[imageError,setImageError]=useState(false);
  const drag=useRef<{x:number;y:number;px:number;py:number;moved:boolean}|null>(null);
  const dragged=useRef(false);
  const fit=Math.min((size.w-64)/sheet.width,(size.h-64)/sheet.height);
  const bw=sheet.width*fit,bh=sheet.height*fit;
  useEffect(()=>{if(!host.current)return;const observer=new ResizeObserver(([entry])=>setSize({w:entry.contentRect.width,h:entry.contentRect.height}));observer.observe(host.current);return()=>observer.disconnect();},[]);
  useEffect(()=>{setZoom(1);setPan({x:0,y:0});setDraft([]);setImageError(false);},[sheet.id]);
  useEffect(()=>setDraft([]),[mode]);
  useEffect(()=>{
    if(!selected?.geometry||selected.sheet_id!==sheet.id)return;
    const pts=points(selected.geometry),cx=pts.reduce((n,p)=>n+p.x,0)/pts.length,cy=pts.reduce((n,p)=>n+p.y,0)/pts.length;
    const z=1.18;setZoom(z);setPan({x:-(cx-.5)*bw*z,y:-(cy-.5)*bh*z});
  },[selected?.id,sheet.id]); // Fit once on selection; editing must not reset the user's view.
  const reset=()=>{setZoom(1);setPan({x:0,y:0});};
  const bounded=(p:{x:number;y:number},z:number)=>({x:Math.max(-bw*z*.85,Math.min(bw*z*.85,p.x)),y:Math.max(-bh*z*.85,Math.min(bh*z*.85,p.y))});
  const changeZoom=(next:number)=>{const z=Math.max(.4,Math.min(6,next));setZoom(z);setPan(p=>bounded(p,z));};
  const selectMode=(value:Mode)=>{setMode(value);setDraft([]);};
  const finish=()=>{if(draft.length>=3){onGeometry({type:'polygon',points:draft},mode);setDraft([]);}};
  const click=(e:React.MouseEvent)=>{
    if(dragged.current){dragged.current=false;return;}
    if(mode==='select'||mode==='pan'||!svg.current)return;
    const r=svg.current.getBoundingClientRect();
    const p={x:(e.clientX-r.left)/r.width,y:(e.clientY-r.top)/r.height};
    if(p.x<0||p.x>1||p.y<0||p.y>1)return;
    if(mode==='mark'||mode==='relocate'){onGeometry({type:'point',point:p},mode);return;}
    const next=[...draft,p];setDraft(next);
    if((mode==='calibrate'||mode==='length')&&next.length===2){onGeometry({type:'line',points:next},mode);setDraft([]);}
  };
  function overlay(item:Item){
    const g=item.geometry;if(!g)return null;
    const active=selected?.id===item.id;
    const color=flags&&item.review_status==='Needs Review'?'#d18c15':colors[item.category]||colors.other;
    const attrs={stroke:color,strokeWidth:active?6:3,vectorEffect:'non-scaling-stroke' as const,fill:'none'};
    const pts=points(g),first=pts[0];
    const markers=g.type==='point'||(['door','window'].includes(item.category)&&g.type==='line');
    let shape;
    if(markers){shape=pts.map((p,j)=><g key={j}><circle cx={p.x*sheet.width} cy={p.y*sheet.height} r={active?18:12} {...attrs} fill={color} fillOpacity={active ? .28 : .14}/><circle cx={p.x*sheet.width} cy={p.y*sheet.height} r={3} fill={color}/></g>);}
    else if(g.type==='polygon'){shape=<polygon points={g.points.map(p=>`${p.x*sheet.width},${p.y*sheet.height}`).join(' ')} {...attrs} fill={color} fillOpacity={active?.18:.07}/>;}
    else if(g.type==='box'){shape=<rect x={g.min.x*sheet.width} y={g.min.y*sheet.height} width={(g.max.x-g.min.x)*sheet.width} height={(g.max.y-g.min.y)*sheet.height} {...attrs} fill={color} fillOpacity={.1}/>;}
    else if(g.type==='line'){shape=<><polyline points={g.points.map(p=>`${p.x*sheet.width},${p.y*sheet.height}`).join(' ')} stroke={color} strokeWidth={18} strokeOpacity={.08} fill="none"/><polyline points={g.points.map(p=>`${p.x*sheet.width},${p.y*sheet.height}`).join(' ')} {...attrs}/></>;}
    return <g key={item.id} className={`overlay ${active?'selected':''}`} style={{cursor:mode==='select'?'pointer':'inherit',opacity:item.review_status==='Rejected'?.25:1}} onClick={e=>{if(mode==='select'){e.stopPropagation();onSelect(item.id);}}} tabIndex={mode==='select'?0:-1} role="button" aria-label={`Select ${item.material_name}`} onKeyDown={e=>{if(e.key==='Enter')onSelect(item.id);}}>
      <title>{item.material_name} · {item.review_status}</title>{shape}
      {(labels||active)&&<g pointerEvents="none"><rect x={first.x*sheet.width+10} y={first.y*sheet.height-24} width={Math.min(item.material_name.length*6+15,270)} height={21} rx={3} fill={color}/><text x={first.x*sheet.width+17} y={first.y*sheet.height-10} fill="white" fontSize={11} fontFamily="Arial">{item.material_name.slice(0,40)}</text></g>}
    </g>;
  }
  const tools:[Mode,typeof Hand,string][]=[['select',MousePointer2,'Select'],['pan',Hand,'Pan'],['calibrate',ScanLine,'Calibrate scale'],['length',Ruler,'Measure length'],['area',Pentagon,'Measure area'],['mark',MapPin,'Place manual count']];
  return <div className="drawing-component">
    <div className="drawing-toolbar"><div className="tool-group">{tools.map(([value,Icon,title])=><button key={value} title={title} aria-label={title} aria-pressed={mode===value} className={mode===value?'active':''} onClick={()=>selectMode(value)}><Icon size={17}/></button>)}</div>
      <div className="tool-group"><button title="Toggle highlights" aria-label="Toggle highlights" className={highlights?'active':''} onClick={()=>setHighlights(!highlights)}>{highlights?<Eye size={17}/>:<EyeOff size={17}/>}</button><button title="Toggle labels" aria-label="Toggle labels" className={labels?'active':''} onClick={()=>setLabels(!labels)}><Tag size={17}/></button><button title="Highlight review flags" aria-label="Highlight review flags" className={flags?'active':''} onClick={()=>setFlags(!flags)}><span className="review-dot"/></button></div>
      <span className="toolbar-spacer"/><div className="tool-group"><button title="Zoom out" aria-label="Zoom out" onClick={()=>changeZoom(zoom/1.2)}><ZoomOut size={17}/></button><span className="zoom-label">{Math.round(zoom*100)}%</span><button title="Zoom in" aria-label="Zoom in" onClick={()=>changeZoom(zoom*1.2)}><ZoomIn size={17}/></button><button title="Fit to screen" aria-label="Fit to screen" onClick={reset}><Maximize size={17}/></button><button title="Reset view" aria-label="Reset view" onClick={reset}><RotateCcw size={16}/></button></div>
    </div>
    <div className={`drawing-canvas mode-${mode}`} ref={host} onClick={click}
      onWheel={e=>{const z=Math.max(.4,Math.min(6,zoom*Math.exp(-e.deltaY*.0015)));const r=e.currentTarget.getBoundingClientRect();const x=e.clientX-r.left-r.width/2,y=e.clientY-r.top-r.height/2;setPan(bounded({x:x-(x-pan.x)*z/zoom,y:y-(y-pan.y)*z/zoom},z));setZoom(z);}}
      onPointerDown={e=>{if(mode==='pan'||e.button===1){e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);drag.current={x:e.clientX,y:e.clientY,px:pan.x,py:pan.y,moved:false};dragged.current=false;}}}
      onPointerMove={e=>{const d=drag.current;if(!d)return;const dx=e.clientX-d.x,dy=e.clientY-d.y;d.moved=d.moved||Math.hypot(dx,dy)>3;setPan(bounded({x:d.px+dx,y:d.py+dy},zoom));}}
      onPointerUp={()=>{dragged.current=!!drag.current?.moved;drag.current=null;}} onPointerCancel={()=>{drag.current=null;}}>
      <div className="drawing-paper" style={{width:bw,height:bh,transform:`translate(-50%, -50%) translate(${pan.x}px, ${pan.y}px) scale(${zoom})`}}>
        <img src={`/api/sheets/${sheet.id}/preview`} alt={`${sheet.label} architectural floor plan`} draggable={false} onError={()=>setImageError(true)}/>
        <svg ref={svg} viewBox={`0 0 ${sheet.width} ${sheet.height}`} aria-label="Drawing overlays">
          {highlights&&[...items].sort((a,b)=>(a.geometry?.type==='polygon'?-1:0)-(b.geometry?.type==='polygon'?-1:0)).filter(i=>i.id!==selected?.id).map(overlay)}
          {selected&&highlights&&overlay(selected)}
          {draft.length>0&&<g pointerEvents="none"><polyline points={draft.map(p=>`${p.x*sheet.width},${p.y*sheet.height}`).join(' ')} fill={mode==='area'?'#2563eb22':'none'} stroke="#2563eb" strokeWidth={3}/>{draft.map((p,i)=><circle key={i} cx={p.x*sheet.width} cy={p.y*sheet.height} r={6} fill="#2563eb"/>)}</g>}
        </svg>
      </div>
      {imageError&&<div className="canvas-message">Drawing could not load. Check the backend and reopen the project.</div>}
      {mode!=='select'&&mode!=='pan'&&<div className="canvas-instruction"><span>{mode==='calibrate'?'Click two endpoints of a known dimension':mode==='length'?'Click the start and end of a segment':mode==='area'?`Click room corners · ${draft.length} vertices`:mode==='relocate'?'Click the corrected location for the selected item':'Click a location to add a manual count'}</span>{mode==='area'&&<button disabled={draft.length<3} onClick={e=>{e.stopPropagation();finish();}}><Check size={15}/> Finish</button>}<button title="Cancel tool" aria-label="Cancel tool" onClick={e=>{e.stopPropagation();selectMode('select');}}><X size={16}/></button></div>}
      <div className="canvas-hint"><Move size={12}/> Scroll to zoom · Pan tool to move</div>
    </div>
    <div className="drawing-footer"><span><span className={`status-dot ${sheet.calibration?'green':'amber'}`}/> Scale: {sheet.calibration?'Calibrated':'Not Calibrated'}</span><span>{sheet.calibration?`${sheet.calibration.distance} ${sheet.calibration.unit} reference`:'Physical measurements require calibration'}</span><span className="sheet-size">{sheet.width.toFixed(0)} × {sheet.height.toFixed(0)} pt</span></div>
  </div>;
}

import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {CountUp} from '../scenes/measure';
import {at} from '../scenes/motion';

export type Direction = {
  kind: 'reaction'|'stamp'|'dispatch'|'compare'|'folder';
  times: Record<string,number>;
  scale: number;
  label: string;
};
type Report = {mode?:string;rows:(string|number)[][];stamp:string;title:string};
const ink='#362417', red='#912e20', paper='#f9ebce', green='#245543';
const plate: React.CSSProperties = {
  position:'absolute',background:paper,border:'7px double',textAlign:'center',
  boxShadow:'0 9px 16px #2c160e40',boxSizing:'border-box',
};

function Letter({width=128}:{width?:number}) {
  return <svg width={width} viewBox="0 0 140 94" fill={paper} stroke={ink} strokeWidth="4" strokeLinejoin="round">
    <rect x="3" y="3" width="134" height="88" rx="5"/>
    <path d="M5 88L70 36L135 88" fill="#ecd7ae"/>
    <path d="M4 5L70 56L136 5Z" fill="#fff7e3"/>
    <circle cx="70" cy="52" r="11" fill={red} stroke={red}/>
    <circle cx="70" cy="52" r="8" fill="none" stroke="#cf7451" strokeWidth="2"/>
  </svg>;
}

function Stamp({label,start,top,left,compact=false}:{left?:number;label:string;start:number;top:number;compact?:boolean}) {
  const f=useCurrentFrame();
  const p=at(f,start,start+7);
  return <div style={{...plate,top,left:left??(compact?176:80),width:compact?300:670,font:label.length>24?'38px Mono':'43px Mono',color:red,
    padding:'12px 0',opacity:p,transform:'rotate('+(compact?6:-4)+'deg) scale('+(1.14-.14*p)+')'}}>{label}</div>;
}

export function Motion({cue,report,count,stampPosition,stampOnPaper=false}:{stampPosition?:{top:number;left:number};stampOnPaper?:boolean;cue:Direction;report?:Report;count?:number}) {
  const f=useCurrentFrame();
  const t=cue.times;
  const show=(start:number)=>at(f,start,start+8);
  if(cue.kind==='reaction') return null;
  if(cue.kind==='compare' && report) {
    if(f<t.paper) return null;
    const link=at(f,t.link,t.difference);
    const mark=at(f,t.mark,t.mark+19);
    return <AbsoluteFill style={{background:'radial-gradient(ellipse at center,#fff4d9,#e2c49c)',color:ink,
      opacity:show(t.paper)}}>
      <div style={{position:'absolute',left:98,width:810,top:282,height:1040,textAlign:'center',
        transform:'translateY('+(1-show(t.paper))*45+'px)'}}>
        <div style={{font:'29px Mono',letterSpacing:6,borderTop:'6px double',paddingTop:14}}>ПРИМЕР СВОДКИ</div>
        <div style={{fontSize:125,letterSpacing:-6,lineHeight:1.2}}>FaktOps</div>
        <div style={{fontSize:47,borderBlock:'7px double',padding:'13px 0'}}>{report.title}</div>
        {report.rows.slice(0,2).map(([name,n],i)=>{
          const start=i?t.second:t.first;
          return <div key={i} style={{...plate,top:355,left:i?422:6,width:382,padding:'20px 0',
            opacity:show(start),transform:'translateY('+(1-show(start))*26+'px)',fontSize:37}}>
            {name}<br/>{report.mode==='statuses'
              ? <span style={{fontSize:41,lineHeight:'106px',color:i?red:green}}>{n}</span>
              : <CountUp from={start} to={start+17} b={Number(n)} style={{fontSize:91,lineHeight:1.16}}/>}
          </div>;
        })}
        <svg style={{position:'absolute',left:0,top:567}} width="810" height="300" fill="none" stroke={red} strokeWidth="6" strokeLinecap="round">
          <path d="M196 0V30Q196 47 217 47H405V89 M614 0V30Q614 47 593 47H405V89" pathLength="1" strokeDasharray="1" strokeDashoffset={1-link}/>
          <path d="M386 71L405 91L424 71" opacity={link}/>
          <ellipse cx="405" cy="194" rx="308" ry="78" transform="rotate(-3 405 194)" pathLength="1" strokeDasharray="1" strokeDashoffset={1-mark}/>
        </svg>
        <div style={{position:'absolute',top:690,left:0,width:'100%',fontSize:56,color:red,opacity:show(t.difference)}}>
          {report.mode==='statuses'
            ? <div style={{lineHeight:'140px'}}>{report.rows[2].join(' ')}</div>
            : <>{report.rows[2][0]}　<CountUp from={t.difference} to={t.stamp-1} b={Number(report.rows[2][1])} style={{fontSize:94}}/></>}
        </div>
        <Stamp label={report.stamp} start={t.stamp} top={896}/>
      </div>
    </AbsoluteFill>;
  }
  return <div style={{position:'absolute',top:256,left:86,width:834,height:1234,overflow:'hidden'}}>
    {cue.kind==='stamp' && <Stamp start={t.stamp} left={stampPosition?.left} top={stampPosition?.top??(stampOnPaper?791:153)} compact={stampOnPaper} label={cue.label}/>}
    {cue.kind==='dispatch' && f>=t.letter && <div style={{...plate,top:842,left:37,width:760,height:136,
      opacity:show(t.letter),display:'flex',alignItems:'center',paddingLeft:34,fontSize:56}}>
      CRM
      <div style={{position:'absolute',left:190,width:450,borderTop:'5px dotted',opacity:1-show(t.check)}}/>
      <div style={{position:'absolute',left:172+418*at(f,t.send,t.check),top:18,opacity:1-show(t.check)}}>
        <Letter/>
      </div>
      <svg width="90" height="90" style={{marginLeft:48}} stroke={green} fill="none" strokeWidth="9">
        <path d="M9 46L34 71L81 14" pathLength="1" strokeDasharray="1" strokeDashoffset={1-at(f,t.check,t.check+13)}/>
      </svg>
      <span style={{color:green,opacity:show(t.status)}}>{cue.label}</span>
    </div>}
    {cue.kind==='folder' && count && f>=t.letter && <div style={{position:'absolute',top:145,left:0,width:834,height:245}}>
      {Array.from({length:Math.min(count,13)},(_,i)=>{
        const start=i===0?t.letter:t.stack+1.6*i;
        const p=show(start);
        const x=i===0?0:Math.ceil(i/2)*(i%2?1:-1);
        return <div key={i} style={{position:'absolute',left:333+x*49,top:10+Math.abs(x)*6,
          transform:'translateY('+((1-p)*75+show(t.close)*39)+'px) rotate('+x*6+'deg)',opacity:p}}>
          <Letter width={164}/>
        </div>;
      })}
      <div style={{...plate,top:100,left:112,width:610,height:104,paddingTop:9,font:'51px Mono',opacity:show(t.open),
        transform:'translateY('+(1-show(t.open))*50+'px)'}}>
        {cue.label} <span style={{background:red,color:paper,padding:'0 15px'}}>
          <CountUp from={t.count} to={t.close} a={1} b={count}/>
        </span>
      </div>
    </div>}
  </div>;
}

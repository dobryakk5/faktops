import {Motion, type Direction} from './Motion';
import {AbsoluteFill, Audio, Composition, Interactive, Img, OffthreadVideo, Sequence, Series,
  continueRender, delayRender, getRemotionEnvironment, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {useEffect, useLayoutEffect, useState} from 'react';
import {ProjectGuides} from '../ProjectGuides';
import timeline from './timeline.json';

const asset = (file: string) => staticFile('projects/faktops/' + file);
const red = '#85271f';
const paper = '#f5e6ca';
const ink = '#2c1e16';
const safe = {left: 86, top: 256, width: 834, height: 1234};
const ramp = (frame: number, start: number, end: number) =>
  interpolate(frame, [start, end], [0, 1], {extrapolateLeft:'clamp', extrapolateRight:'clamp'});
type Flow = {from: number; left: string; right: string};
type Report = {from: number; title: string; rows: (string | number)[][]; stamp: string};
type Shot = {
  motion?: Direction;
  file: string;
  trim?: number;
  frames: number;
  headline: string;
  band?: number;
  impact?: boolean;
  accent?: string;
  aside?: string;
  asideFrame?: number;
  drafts?: {from:number; count:number};
  thought?: string;
  flow?: Flow;
  report?: Report;
  still?: boolean;
  receipt?: string;
  stampOnPaper?: boolean;
  stampPosition?: {left:number; top:number};
  sound?: string;
};

function ArrowNote({flow}: {flow: Flow}) {
  const frame = useCurrentFrame() - flow.from;
  if (frame < 0) return null;
  const stroke = ramp(frame, 5, 18);
  return <div style={{position:'absolute',top:855,left:20,right:20,display:'flex',
    justifyContent:'space-between',alignItems:'center',fontSize:47,color:ink,
    background:paper,borderBlock:'6px double #693728',padding:'15px 28px',
    opacity:ramp(frame,0,5),transform:'translateY('+(1-ramp(frame,0,6))*16+'px)'}}>
    <span>{flow.left}</span>
    <svg width="176" height="66" viewBox="0 0 176 66" fill="none" stroke={red}
      strokeWidth="7" strokeLinecap="round" strokeLinejoin="round">
      <path d="M8 40 Q80 8 165 38" pathLength="1" strokeDasharray="1" strokeDashoffset={1-stroke}/>
      <path d="M140 14 L165 38 L134 53" opacity={ramp(frame,16,19)}/>
    </svg>
    <span style={{color:red,opacity:ramp(frame,17,22)}}>{flow.right}</span>
  </div>
}

function Newspaper({report}: {report: Report}) {
  const frame = useCurrentFrame() - report.from;
  if (frame < 0) return null;
  const enter = ramp(frame, 0, 8);
  const stamp = ramp(frame, 90, 95);
  const rows = report.rows;
  return <AbsoluteFill style={{background:'radial-gradient(ellipse at center,#fbefd8,#e3c9a1)',opacity:enter}}>
    <div style={{position:'absolute',...safe,overflow:'hidden'}}>
      <div style={{margin:'36px 20px', textAlign:'center', transform:'translateY(' + (1-enter)*48 + 'px)'}}>
        <div style={{font:'30px Mono',letterSpacing:6,borderTop:'5px solid',paddingTop:22}}>ПРИМЕР СВОДКИ</div>
        <div style={{fontSize:138,letterSpacing:-7,lineHeight:1.2}}>FaktOps</div>
        <div style={{fontSize:48,borderBlock:'7px double',padding:'18px 0',marginBottom:46}}>{report.title}</div>
        {rows.map(([label,count],index)=>{
          const reveal = ramp(frame, 9+index*25, 16+index*25);
          return <div key={label} style={{opacity:reveal,transform:'translateY('+(1-reveal)*20+'px)',
            display:'flex', alignItems:'center',justifyContent:'space-between',padding:'0 14px',
            borderBottom:'2px dotted #815c42',color:index===rows.length-1?red:ink,fontSize:49,height:128}}>
            <span>{label}</span><span style={{fontSize:87}}>{count}</span>
          </div>
        })}
        <div style={{margin:'66px auto 0',width:710,border:'8px double',padding:'16px 0',
          color:red,font:'43px Mono',opacity:stamp,transform:'rotate(-4deg) scale('+(1.08-.08*stamp)+')'}}>{report.stamp}</div>
      </div>
    </div>
  </AbsoluteFill>
}

function Scene({shot}: {shot: Shot}) {
  const frame = useCurrentFrame();
  const aside = ramp(frame, shot.asideFrame ?? 0, (shot.asideFrame ?? 0)+6);
  const titleY = shot.band ? Math.max(282,shot.band) - safe.top : 67;
  return <AbsoluteFill>
    <AbsoluteFill style={{transform:shot.motion && frame>=shot.motion.times.cut ?
      'scale('+shot.motion.scale+')':'none',transformOrigin:'50% 45%'}}>
    {shot.still
      ? <Img src={asset(shot.file)} style={{width:'100%',height:'100%',objectFit:'cover'}}/>
      : <OffthreadVideo muted src={asset(shot.file)} trimBefore={shot.trim} style={{width:'100%',height:'100%'}}/>}
    </AbsoluteFill>
    {shot.sound && <Sequence from={21}><Audio src={asset(shot.sound)} volume={0.45}/></Sequence>}
    <div style={{position:'absolute', ...safe,overflow:'hidden'}}>
      <div style={{position:'absolute',top:titleY,left:6,right:6,textAlign:'center',whiteSpace:'nowrap',
        transform:'translateY(-50%) scale('+(shot.impact?0.79+0.21*ramp(frame,0,4):1)+')',
        fontSize:shot.impact?86:shot.band?47:shot.headline.length>21?43:54, color:shot.impact?red:ink,
        lineHeight:1.05,background:shot.band?'transparent':paper,
        borderBlock:shot.band?'none':'6px double #63331e',padding:shot.band?0:'15px 0'}}>
        {shot.accent ? shot.headline.split(shot.accent).map((part,i)=><span key={i}>{i>0 && <span style={{color:red}}>{shot.accent}</span>}{part}</span>) : shot.headline}
      </div>
      {shot.flow && <ArrowNote flow={shot.flow}/>}
      {shot.thought && <div style={{position:'absolute',top:145,left:0,right:0,textAlign:'center',
        opacity:ramp(frame,6,11),fontSize:54}}>
        <span style={{background:paper,padding:'6px 26px',borderBottom:'4px solid '+red}}>{shot.thought}</span>
      </div>}
      {shot.receipt && <div style={{position:'absolute',bottom:290,left:130,right:130,
        textAlign:'center',background:paper,border:'10px double',font:'76px Mono',color:red,
        opacity:ramp(frame,17,21),transform:'rotate(-5deg) scale('+(1+0.16*(1-ramp(frame,17,22)))+')'}}>
        {shot.receipt}
      </div>}
      {!shot.motion && shot.drafts && <DraftFolder {...shot.drafts}/>}
      {shot.aside && <div style={{position:'absolute',top:139,right:20,color:red,background:paper,
        border:'5px double',font:'39px Mono',padding:'8px 18px',opacity:aside,
        transform:'rotate(-3deg) scale('+(0.85+0.15*aside)+')'}}>{shot.aside}</div>}
    </div>
    {shot.motion ? <Motion stampPosition={shot.stampPosition} stampOnPaper={shot.stampOnPaper} cue={shot.motion} report={shot.report} count={shot.drafts?.count}/> : shot.report && <Newspaper report={shot.report}/>}
  </AbsoluteFill>
}

function DraftFolder({from,count}:{from:number;count:number}) {
  const f = useCurrentFrame()-from;
  if (f<0) return null;
  return <div style={{position:'absolute',top:144,left:125,width:580,height:146,
    opacity:ramp(f,0,6),transform:'translateY('+(1-ramp(f,0,7))*28+'px)'}}>
    {[0,1,2].map(i=><div key={i} style={{position:'absolute',left:65,top:25,
      width:450,height:98,background:'#fff9ea',border:'4px solid '+ink,
      transform:'rotate('+((i-1)*9*ramp(f,3,14))+'deg)'}}/>)}
    <div style={{position:'absolute',inset:'42px 0 0',background:paper,border:'8px double '+ink,
      font:'50px Mono',display:'flex',justifyContent:'space-evenly',alignItems:'center'}}>
      ЧЕРНОВИКИ
      <span style={{color:paper,background:red,padding:'0 14px',opacity:ramp(f,10,14),
        transform:'scale('+(1.25-.25*ramp(f,10,16))+')'}}>{count}</span>
    </div>
  </div>
}

const Episode = ({showGuides}: {showGuides:boolean}) => {
  const frame = useCurrentFrame();
  const [ready, setReady] = useState(false);
  useLayoutEffect(() => {
    if (!ready || !getRemotionEnvironment().isRendering) return;
    const root = document.getElementById('episode')!;
    const box = root.getBoundingClientRect();
    const scale = box.width / 1080;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const range = document.createRange();
    while (walker.nextNode()) {
      if (!walker.currentNode.textContent?.trim()) continue;
      range.selectNodeContents(walker.currentNode);
      const rect = range.getBoundingClientRect();
      if (!rect.width) continue;
      if (rect.left < box.left + 72*scale || rect.right > box.left + 930*scale ||
          rect.top < box.top + 250*scale || rect.bottom > box.top + 1500*scale) {
        throw new Error('Text outside safe area at frame ' + frame + ': ' + walker.currentNode.textContent);
      }
    }
  }, [frame,ready]);
  const [handle] = useState(()=>delayRender('FaktOps fonts'));
  useEffect(()=>{
    Promise.all([['News',timeline.fonts.serif],['Mono',timeline.fonts.mono]].map(async ([name,file])=>{
      const face = await new FontFace(name,'url('+asset(file)+')').load();
      document.fonts.add(face);
    })).then(()=>{setReady(true); continueRender(handle);});
  },[handle]);
  const shifts = (timeline as {captionOffsets?: {from:number;to:number;bottom:number}[]}).captionOffsets;
  const captionBottom = shifts?.find(entry=>frame>=entry.from && frame<entry.to)?.bottom ?? 52;
  return <AbsoluteFill id="episode" style={{background:ink,color:ink,fontFamily:'News'}}>
    <Audio src={asset(timeline.audio)}/>
    <Series>{timeline.scenes.map((shot,index)=>
      <Series.Sequence key={index} name={shot.headline} durationInFrames={shot.frames}>
        <Scene shot={shot as unknown as Shot}/>
      </Series.Sequence>)}</Series>
    <Sequence name="Субтитры" durationInFrames={duration}>
      <div style={{position:'absolute',...safe,overflow:'hidden'}}>
        {timeline.captions.map(([from,to,text])=>
          <Interactive.Div key={from} name={String(text)} from={Number(from)} durationInFrames={Number(to)-Number(from)}
            style={{position:'absolute',left:'50%',translate:'-50% 0',bottom:captionBottom,width:'max-content',
              maxWidth:774,background:'rgba(38,25,18,.94)',color:'#fff6e3',
              fontSize:(timeline as {captionSize?:number}).captionSize ?? 54,
              lineHeight:1.18,padding:'12px 24px',textAlign:'center'}}>{text}</Interactive.Div>)}
      </div>
    </Sequence>
    {showGuides && !getRemotionEnvironment().isRendering && <>
      <ProjectGuides opacity={0.25}/>
      <div style={{position:'absolute',...safe,border:'3px dashed #82f2ad',pointerEvents:'none'}}/>
    </>}
  </AbsoluteFill>
};
const duration = timeline.scenes.reduce((sum,shot)=>sum+shot.frames,0);
export const LocalCompositions = () => <Composition id={timeline.id} component={Episode}
  width={1080} height={1920} fps={timeline.fps} durationInFrames={duration} defaultProps={{showGuides:true}}/>;

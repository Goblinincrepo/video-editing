'use strict'
const fs=require('fs'), path=require('path'), os=require('os'), {execFileSync}=require('child_process')
const home=process.env.GOBLIN_STUDIO_HOME||path.join(os.homedir(),'AppData','Local','GoblinStudio')
function scan(root,project,probe=path.join(home,'Runtime','ffprobe.exe')){
 const read=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))
 const current=read(path.join(root,'current.json'))
 if(!project)throw Error('Provide the exact project name. Active project: '+current.project)
 const projects=current.projects||[{name:current.project,entries:current.entries}]
 const matches=projects.filter(p=>p.name===(project||current.project))
 if(matches.length!==1)throw Error(matches.length?'Duplicate project name. Rename one project.':'Project absent from local index. Open it in Goblin Studio.')
 const records=new Map()
 for(const a of matches[0].entries){
  if(records.has(a.id)){records.get(a.id).chapters.push(a.chapter);continue}
  const item={id:a.id,name:a.name,type:a.type,chapters:[a.chapter]}
  records.set(a.id,item)
  try{
   if(!/^[0-9a-f-]{36}$/i.test(a.id)||a.linked===false)throw Error('Not linked')
   const s=read(path.join(root,a.id,'source.json'))
   if(!/^[a-z]:[\\/]/i.test(s.file)||path.resolve(s.file).toLowerCase().startsWith(path.resolve(root).toLowerCase()+path.sep))throw Error('Not a local original')
   if(path.basename(s.file).toLowerCase()!==String(a.name).toLowerCase())throw Error('File name mismatch. Verify the linked asset.')
   const stat=fs.statSync(s.file)
   if(!stat.isFile()||stat.size!==s.size||Math.abs(stat.mtimeMs-s.mtime)>2)throw Error('Recording changed')
   const streams=JSON.parse(execFileSync(probe,['-v','error','-protocol_whitelist','file','-show_entries','stream=codec_type,width,height,avg_frame_rate:format=duration','-of','json','-i',s.file],{windowsHide:true,timeout:30000,stdio:['ignore','pipe','pipe']}))
   const audioTracks=streams.streams.filter(x=>x.codec_type==='audio').length
   if(a.type==='audio'&&!audioTracks)throw Error('No audio')
   const v=streams.streams.find(x=>x.codec_type==='video')
   if(a.type==='video'&&!v)throw Error('No video')
   if(a.type==='video'&&v.height<=540&&String(v.avg_frame_rate).split('/').map(Number).reduce((x,y)=>x/y)<=12.1)throw Error('Preview-quality video. Check original.')
   Object.assign(item,{file:s.file,bytes:s.size,audioTracks,video:v,duration:streams.format?.duration})
  } catch(e){item.error=e.code==='ENOENT'?'Missing link or file':e.message.split('\n')[0]}
 }
 const originals=[...records.values()]
 return {host:os.hostname(),project:matches[0].name,ready:originals.length>0&&originals.every(x=>!x.error),originals}
}
module.exports=scan
if(require.main===module){
 try{const r=scan(path.join(home,'Media'),process.argv[2]);console.log(JSON.stringify(r,null,2));if(!r.ready)process.exitCode=2}
 catch(e){console.error(e.message);process.exitCode=1}
}

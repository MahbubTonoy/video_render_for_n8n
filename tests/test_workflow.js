// Local behavioral tests. They do not contact n8n, Cloudflare, Render, or Meta.
const fs = require('fs'); const path=require('path'); const assert=require('assert');
const workflow=JSON.parse(fs.readFileSync(path.join(__dirname,'..','mahbub_tonoy_animated_reels_n8n.json')));
const nodes=Object.fromEntries(workflow.nodes.map(n=>[n.name,n]));
const AsyncFunction=Object.getPrototypeOf(async function(){}).constructor;
let passed=0;
function ok(value,msg){assert.ok(value,msg);passed++;}
async function rejects(fn,pattern){await assert.rejects(fn,pattern);passed++;}
const sample=JSON.parse(fs.readFileSync(path.join(__dirname,'..','examples','sample_job.json')));
const story={post_day:'2026-12-19',key:'https://web.dev/test-story',mode:'source_update',category:'AI',source_name:'web.dev',source_url:'https://web.dev/test-story',source_published_at:'2026-12-18T12:00:00.000Z'};
const settings={cloudflare_account_id:'a'.repeat(32),facebook_page_id:'12345',renderer_base_url:'https://renderer.example.com',duration_seconds:30,video_width:720,news_max_age_hours:72,facebook_graph_version:'v26.0',publish_hour:7,publish_minute:0,publish_enabled:false,allow_manual_publish:false};
const post={topic:'অটোমেশন',headline:'অটোমেশন চালুর আগে কী দেখবেন',caption:'অটোমেশন চালুর আগে টেস্ট করে দেখুন।',hashtags:['#Automation','#বাংলা'],image_prompt:'An unbranded developer desk in natural light.',scenes:sample.scenes,skip:false};
function context(extra={}){return {settings:{...settings},story:{...story},state:{reels:[]},mode:'test',index:0,...extra};}
async function execute(name,input,c=context()){
 const data={'Reel Settings':{json:c.settings},'Check Settings':{json:c.settings},'Pick Story':{json:c.story},'Prepare Storyboard':{json:c.post||{...c.story,...post}},'Preview Reel':c.preview||{json:{file_size:12345},binary:{data:{data:'dummy'}}},'Attach Reel Bytes':{json:{video_id:'123456'}},...c.extraNodes};
 const items=Array.isArray(input)?input:[{json:input}];
 const select=(name)=>({first:()=>{if(!data[name])throw new Error('Missing test stub: '+name);return data[name];}});
 const fn=new AsyncFunction('$input','$','$execution','$getWorkflowStaticData','$runIndex','$json','$now',nodes[name].parameters.jsCode);
 return fn.call({helpers:{getBinaryDataBuffer:async()=>c.buffer||Buffer.from('0000ftyp00000000')}},
 {first:()=>items[0],all:()=>items},select,{mode:c.mode,id:'local-test-1'},()=>c.state,c.index,items[0]?.json,
 {setZone:()=>({toISODate:()=> '2026-12-19',toMillis:()=>Date.parse('2026-12-19T00:00:00Z')})});
}
(async()=>{
 const names=workflow.nodes.map(n=>n.name),ids=workflow.nodes.map(n=>n.id);
 ok(new Set(names).size===names.length,'unique names');ok(new Set(ids).size===ids.length,'unique IDs');
 ok(workflow.active===false,'import starts inactive');
 ok(workflow.settings.timezone==='Asia/Dhaka','timezone');
 for(const [name,v] of Object.entries(workflow.connections)){assert(nodes[name]);for(const output of v.main)for(const edge of output)assert(nodes[edge.node]);}passed++;
 const s=nodes['Reel Settings'].parameters.assignments.assignments;ok(s.find(x=>x.name==='publish_enabled').value===false,'safe publishing');ok(s.find(x=>x.name==='allow_manual_publish').value===false,'safe manual');
 for(const n of workflow.nodes){if(n.parameters.jsCode)new AsyncFunction(n.parameters.jsCode);}passed++;
 let result=await execute('Prepare Storyboard',{success:true,result:{response:JSON.stringify(post)}});
 ok(result[0].json.scenes.length===5,'five scenes');ok(result[0].json.caption.includes(story.source_url),'source attribution');ok(result[0].json.hashtags.includes('#MahbubTonoy'),'brand hashtag');
 result=await execute('Prepare Storyboard',{result:{response:{choices:[{message:{content:JSON.stringify({...post,topic:['AI','Automation']})}}]}}});
 ok(result[0].json.topic==='AI, Automation','array/wrapper parsing');
 await rejects(()=>execute('Prepare Storyboard',{result:{response:JSON.stringify({...post,skip:true,reason:'not enough facts'})}}),/Editorial/);
 await rejects(()=>execute('Prepare Storyboard',{result:{response:'{'} }),/JSON/);
 await rejects(()=>execute('Prepare Storyboard',{result:{response:JSON.stringify({...post,scenes:[]})}}),/five/);
 await rejects(()=>execute('Prepare Storyboard',{result:{response:JSON.stringify({...post,scenes:[{heading:'a'.repeat(90),body:'বাংলা'},...sample.scenes.slice(1)]})}}),/Bangla|long/);
 result=await execute('Prepare Storyboard',{result:{response:JSON.stringify(post)}},context({story:{...story,mode:'evergreen',source_url:'',source_name:''}}));ok(result[0].json.caption.includes('কোনো নতুন ঘোষণার খবর নয়'),'evergreen label');
 result=await execute('Build Render Job',{success:false,error:'quota'});ok(result[0].json.image_base64==='','artwork fallback');ok(result[0].json.duration_seconds===30,'duration');
 result=await execute('Publishing Gate',{data:1});ok(result.length===0,'off gate');
 result=await execute('Publishing Gate',{data:1},context({settings:{...settings,publish_enabled:true}}));ok(result.length===0,'manual protected');
 result=await execute('Publishing Gate',{data:1},context({settings:{...settings,publish_enabled:true,allow_manual_publish:true}}));ok(result.length===1,'manual explicit consent');
 result=await execute('Publishing Gate',{data:1},context({mode:'production',settings:{...settings,publish_enabled:true}}));ok(result.length===1,'scheduled enabled');
 result=await execute('Publishing Gate',{data:1},context({mode:'production',settings:{...settings,publish_enabled:true},state:{reels:[{day:story.post_day,key:'other'}]}}));ok(result.length===0,'duplicate day guard');
 await rejects(()=>execute('Check Settings',{...settings,duration_seconds:1800}),/15–60/);
 ok((await execute('Check Settings',settings)).length===1,'settings valid');
 await rejects(()=>execute('Inspect Render Status',{status:'done',metadata:{audio:"voiceover",duration_seconds:1800,width:720,height:1280}}),/validation/);
 ok((await execute('Inspect Render Status',{status:'done',metadata:{audio:"voiceover",duration_seconds:30,width:720,height:1280}}))[0].json.ready,'valid render');
 await rejects(()=>execute('Inspect Render Status',{status:'rendering'},context({index:89})),/polling/);
 await rejects(()=>execute('Attach Reel Bytes',{video_id:'12345',upload_url:'https://evil.example/video-upload/12345'}),/unknown host/);
 ok((await execute('Attach Reel Bytes',{video_id:'12345',upload_url:'https://rupload.facebook.com/video-upload/v26.0/12345'})).length===1,'valid Meta upload');
 await rejects(()=>execute('Check Upload Result',{success:false}),/confirm/);
 ok((await execute('Inspect Facebook Status',{status:{video_status:'ready',publishing_phase:{status:'complete',publish_status:'published'}}}))[0].json.published,'publication confirmed');
 ok(!(await execute('Inspect Facebook Status',{status:{video_status:'ready',publishing_phase:{status:'complete',publish_status:'draft'}}}))[0].json.published,'draft not treated as published');
 await rejects(()=>execute('Inspect Facebook Status',{status:{video_status:'error'}}),/error/);
 const c=context({mode:'production'});await execute('Remember Published Reel',{},c);ok(c.state.reels.length===1,'history stored in mock');
 const base=Date.parse('2026-12-19T00:00:00Z');
 const articles=[{json:{link:'https://web.dev/new-source',title:'JavaScript developer update',content:'Developer reference material. '.repeat(25),isoDate:new Date(base-1000).toISOString()}}];
 result=await execute('Pick Story',articles);ok(result[0].json.mode==='source_update','recent official source selected');
 articles[0].json.isoDate=new Date(base+3600000).toISOString();result=await execute('Pick Story',articles);ok(result[0].json.mode==='evergreen','future-dated sources rejected');
 console.log(`PASS: ${passed} local workflow checks. No live API calls made.`);
})().catch(e=>{console.error(e);process.exit(1);});

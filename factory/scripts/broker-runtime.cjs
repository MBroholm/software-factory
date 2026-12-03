// Pure typed request translation. Original URLs are parsed locally, never sent to runner.
function brokerSorted(v){if(Array.isArray(v))return '['+v.map(brokerSorted).join(',')+']';if(v&&typeof v==='object')return '{'+Object.keys(v).sort().map(k=>JSON.stringify(k)+':'+brokerSorted(v[k])).join(',')+'}';return JSON.stringify(v);}
function brokerSourceDigest(issue,comments){
 const human=comments.filter(c=>c.user?.id===OWNER_ID&&!/^(?:<!--\s*)?factory:[a-z][a-z0-9_-]*:v[123]\b/.test(lf(c.body))&&!/^answer [a-f0-9-]{36}-q1: [\s\S]*\nscope: unchanged$/.test(lf(c.body)));
 return sha256(JSON.stringify({title:lf(issue.title),body:lf(issue.body),owner_comments:human.map(c=>({id:c.id,body:lf(c.body)})).sort((a,b)=>a.id-b.id)}));
}
function brokerRequest(name,method,url,body,scope,execution,page=1){
 const base='https://api.github.com/repos/'+REPOSITORY+'/';demand(typeof url==='string'&&url.startsWith(base),'Fixed repository required');
 const [route,query='']=url.slice(base.length).split('?'),q={};for(const pair of query.split('&').filter(Boolean)){const[k,v]=pair.split('=');demand(!Object.hasOwn(q,k),'Duplicate source query');q[k]=decodeURIComponent(v??'');}
 demand(Object.keys(q).every(k=>['state','sort','direction','labels'].includes(k))&&(!q.sort||q.sort==='created')&&(!q.direction||q.direction==='asc'),'Unknown source query');
 let operation,parameters_,m;const number=s=>{const n=Number(s);demand(Number.isSafeInteger(n)&&n>0,'Positive resource required');return n;};
 if(method==='GET'){
  if(route==='issues'){operation='list_issues';parameters_={state:q.state??'open',labels:q.labels?[q.labels]:[],page,per_page:100};}
  else if(route==='issues/events'){operation='list_repository_events';parameters_={page,per_page:100};}
  else if(route==='pulls'){operation='list_pulls';parameters_={state:q.state??'open',page,per_page:100};}
  else if((m=route.match(/^issues\/(\d+)\/(comments|events)$/))){operation=m[2]==='comments'?'list_comments':'list_events';parameters_={issue_number:number(m[1]),page,per_page:100};}
  else if((m=route.match(/^issues\/(\d+)$/))){operation='get_issue';parameters_={issue_number:number(m[1])};}
  else if((m=route.match(/^issues\/comments\/(\d+)$/))){operation='get_comment';parameters_={comment_id:number(m[1])};}
  else if((m=route.match(/^pulls\/(\d+)$/))){operation='get_pull';parameters_={pr_number:number(m[1])};}
  else if((m=route.match(/^git\/ref\/heads\/(main|issue-[1-9][0-9]*)$/))){operation='get_ref';parameters_={ref:m[1]};}
  else if((m=route.match(/^commits\/([a-f0-9]{40})$/))){operation='get_commit';parameters_={sha:m[1]};}
  else demand(false,'Unmapped broker read');
 }else{
  demand(scope?.effect && Object.keys(q).length===0,'Scoped write required');
  if(method==='POST'&&(m=route.match(/^issues\/(\d+)\/comments$/))){operation='post_comment';parameters_={issue_number:number(m[1]),purpose:scope.purpose,body:body.body};}
  else if(method==='POST'&&route==='pulls'){operation='create_pr';parameters_={issue_number:scope.issue_number,head:body.head,base:body.base,sha:scope.sha,title:body.title,body:body.body};}
  else if(method==='POST'&&(m=route.match(/^issues\/(\d+)\/labels$/))){
   demand(Array.isArray(body.labels)&&body.labels.length===1,'Single additive label required');const to=body.labels[0];
   operation=scope.special==='resume_answer'?'resume_answer':to==='Flagged'?'add_flagged':'add_state';
   parameters_=operation==='add_state'?{issue_number:number(m[1]),from_state:scope.from_state,to_state:to}:{issue_number:number(m[1])};
  }else if(method==='DELETE'&&(m=route.match(/^issues\/(\d+)\/labels\/([^/]+)$/))){
   operation=scope.special==='complete_answer'?'complete_answer':'remove_state';
   parameters_=operation==='complete_answer'?{issue_number:number(m[1])}:{issue_number:number(m[1]),from_state:decodeURIComponent(m[2]),to_state:scope.to_state};
  }else demand(false,'Unmapped broker write');
 }
 const request={contract_version:2,request_id:'',operation,repository:REPOSITORY,parameters:parameters_,effect:method==='GET'?null:scope.effect};
 const digest=sha256(brokerSorted({execution:String(execution),name,operation,parameters:parameters_,effect:request.effect}));
 request.request_id=digest.slice(0,8)+'-'+digest.slice(8,12)+'-5'+digest.slice(13,16)+'-a'+digest.slice(17,20)+'-'+digest.slice(20,32);
 return request;
}
module.exports = {brokerSorted,brokerSourceDigest,brokerRequest};

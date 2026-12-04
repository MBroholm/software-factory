'use strict';
// Fake external routing for graph tests only. Real authorization has its own tests.
function decode(url,method,body){
 if(!url.endsWith('/v2/github/dispatch'))return {url,method,body};
 const r=body,a=r.parameters??r.arguments,base='https://api.github.com/repos/'+r.repository+'/';let path,data=null,m='GET';
 switch(r.operation){
 case 'list_issues':path='issues?state='+a.state;break;
 case 'list_pulls':path='pulls?state='+a.state;break;
 case 'list_repository_events':path='issues/events';break;
 case 'list_comments':path=`issues/${a.issue_number}/comments`;break;
 case 'list_events':path=`issues/${a.issue_number}/events`;break;
 case 'get_issue':path='issues/'+a.issue_number;break;
 case 'get_comment':path='issues/comments/'+a.comment_id;break;
 case 'get_pull':path='pulls/'+a.pr_number;break;
 case 'get_ref':path='git/ref/heads/'+a.ref;break;
 case 'get_commit':path='commits/'+a.sha;break;
 case 'post_comment':m='POST';path=`issues/${a.issue_number}/comments`;data={body:a.body};break;
 case 'create_pr':m='POST';path='pulls';data={head:a.head,base:a.base,title:a.title,body:a.body};break;
 case 'add_state':case 'add_flagged':case 'resume_answer':m='POST';path=`issues/${a.issue_number}/labels`;data={labels:[r.operation==='resume_answer'?'Approved':r.operation==='add_flagged'?'Flagged':a.to_state]};break;
 case 'remove_state':case 'complete_answer':m='DELETE';path=`issues/${a.issue_number}/labels/`+encodeURIComponent(r.operation==='complete_answer'?'Waiting for you':a.from_state);break;
 default:throw Error('Unmapped fake broker operation');
 }
 return {url:base+path,method:m,body:data};
}
module.exports={decode};

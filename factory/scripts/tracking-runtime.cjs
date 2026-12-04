// Conservative current-attempt association; no repair, merge or approval authority.
function trackingCandidates(issues) {
 demand(new Set(issues.map(i=>i.number)).size===issues.length,'Duplicate issue pages');
 return issues.filter(i=>!i.pull_request && i.user?.id===OWNER_ID && i.labels?.some(l=>STATES.includes(typeof l==='string'?l:l.name)) && (['Building','Your QA'].includes(state(i)) || (i.state==='closed' && state(i)!=='Done'))).sort((a,b)=>a.number-b.number);
}
function trackingPlan(...args) {return trackingV3Plan(...args);}
module.exports = {trackingCandidates,trackingPlan};

// Collection plans are pure. Generated HTTP stages journal before each external write.
function publicText(value) {
 return String(value??'').replace(/(?:gh[pousr]_|github_pat_|sk-)[A-Za-z0-9_-]+/g,'[redacted]').replace(/Bearer\s+\S+/gi,'[redacted]').replace(/[\x00-\x08\x0b-\x1f\x7f]/g,'').slice(0,4096);
}
function collectionPlan(...args) {return factoryCollectionPlan(...args);}
function failurePlan(...args) {return factoryFailurePlan(...args);}
module.exports = {publicText,collectionPlan};

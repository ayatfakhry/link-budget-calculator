// Reads JSON cases from argv[2], prints the JS link_budget results as JSON.
const LB = require("../web/linkbudget.js");
const cases = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
console.log(JSON.stringify(cases.map(c => LB.linkBudget(c))));
console.log(JSON.stringify([LB.requiredEbn0Db(1e-5), LB.requiredEbn0Db(1e-6), LB.berBpskQpsk(9.6), LB.fsplDb(2000, 2.2e9), LB.slantRangeKm(500, 10), LB.dishGainDbi(3, 2.2e9, 0.55)]));

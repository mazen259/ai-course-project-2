"use strict";
const byId = id => document.getElementById(id);
const descriptions = {
  "DFS": "Follow one branch until it ends, then backtrack.",
  "BFS": "Find a complete plan with the fewest actions.",
  "UCS": "Expand the lowest energy spent so far.",
  "IDA*": "Search depth-first with an increasing estimated-energy limit.",
  "A*": "Balance energy spent with estimated work remaining.",
  "Greedy": "Prioritize the state with the least estimated work left.",
};
let scenarios, algorithms, plan, index = 0, timer = null;
function stop() { clearInterval(timer); timer = null; byId("play").textContent = "Play"; }
function floor() { return scenarios[byId("scenario").value]; }
function paint() {
  const room = floor(), actions = plan?.actions || [];
  const [position, dirt] = plan ? plan.frames[index] : [room.start, room.dirt.reduce((m,n)=>m | (1 << n),0)];
  let count = 0;
  const cells = [...room.rows.join("")].map((type, n) => {
    const cell = document.createElement("div"), dirty = Boolean(dirt & (1 << n));
    if (dirty) count++;
    cell.className = "cell " + ({"#":"block","~":"rug",".":"tile"})[type];
    const items = [type === "#" ? "furniture" : type === "~" ? "carpet" : "tile"];
    if (type === "#") cell.innerHTML = '<i class="furniture"></i>';
    if (dirty) {cell.innerHTML += '<i class="dirt"></i>'; items.push("dirty");}
    if (n === position) {cell.innerHTML += '<i class="bot '+(dirty?'underbot':'')+'"></i>'; items.push("vacuum");}
    cell.setAttribute("role","img");
    cell.setAttribute("aria-label", 'Row '+(Math.floor(n/5)+1)+', column '+(n%5+1)+': '+items.join(", "));
    return cell;
  });
  byId("board").replaceChildren(...cells);
  byId("floorName").textContent = room.name;
  byId("patches").textContent = count + (count === 1 ? " dirty patch" : " dirty patches");
  byId("step").textContent = "Step "+index+" / "+actions.length;
  byId("back").disabled = index === 0;
  byId("next").disabled = index >= actions.length;
  byId("seek").max = actions.length; byId("seek").value = index;
  byId("seek").disabled = byId("play").disabled = !actions.length;
  document.querySelectorAll(".action").forEach((chip,i)=>chip.classList.toggle("current",i === index-1));
}
function timeText(ms) { return ms < .01 ? "<0.01" : ms.toFixed(2); }
function solve(a) { return JSON.parse(window.solveVacuum(byId("scenario").value,a)); }
function showPlan(data) {
  stop(); index = 0; plan = data;
  const metrics = [["Energy", data.cost ?? "—"],["Actions",data.actions.length],["Expanded",data.expanded],["Time (ms)", timeText(data.ms)]];
  let grid = document.createElement("div"); grid.className = "result-grid";
  for (const [label, value] of metrics) {
    let el = document.createElement("div"); el.className = "metric";
    let name = document.createElement("small"), num = document.createElement("b");
    name.textContent=label; num.textContent=value; el.append(name,num); grid.append(el);
  }
  let strip = document.createElement("div"); strip.className = "actions";
  data.actions.forEach(action => { const chip=document.createElement("span"); chip.className="action"+(action==="Clean"?" clean":""); chip.textContent=action; strip.append(chip); });
  if (!data.actions.length) strip.textContent = data.solved ? "The floor is already clean." : "No cleaning plan found.";
  byId("result").replaceChildren(grid,strip);
  byId("state").textContent = data.algorithm + " · " + (data.solved ? "Solved" : "No solution");
  paint();
}
function reset() {
  stop(); index=0; plan=null;
  byId("hint").textContent=descriptions[byId("algorithm").value];
  byId("state").textContent="Ready to search";
  byId("result").replaceChildren(); byId("comparison").hidden=true; paint();
}
window.initLab = function(raw) {
  [scenarios,algorithms]=JSON.parse(raw);
  for (const [key, room] of Object.entries(scenarios)) byId("scenario").add(new Option(room.name,key));
  for (const name of algorithms) byId("algorithm").add(new Option(name,name));
  byId("algorithm").value="A*"; reset();
  byId("run").disabled=byId("compare").disabled=false;
  byId("scenario").onchange=byId("algorithm").onchange=reset;
  byId("run").onclick=()=>showPlan(solve(byId("algorithm").value));
  byId("compare").onclick=()=>{
    const runs=algorithms.map(solve); showPlan(runs.find(r=>r.algorithm===byId("algorithm").value));
    const body=document.querySelector("tbody"); body.replaceChildren();
    runs.forEach(r=>{ const tr=body.insertRow(); for(const v of [r.algorithm,r.solved?"Solved":"No solution",r.actions.length,r.cost??"—",r.expanded,timeText(r.ms)]) tr.insertCell().textContent=v; });
    byId("pair").textContent=floor().name; byId("comparison").hidden=false; byId("comparison").scrollIntoView({block:"nearest"});
  };
  byId("back").onclick=()=>{stop();index--;paint();}; byId("next").onclick=()=>{stop();index++;paint();};
  byId("seek").oninput=e=>{stop();index=Number(e.target.value);paint();};
  byId("play").onclick=()=>{
    if(timer) {stop();return;}
    if(index===plan.actions.length) index=0;
    paint(); byId("play").textContent="Pause";
    timer=setInterval(()=>{index++;paint();if(index===plan.actions.length) stop();},420);
  };
  showPlan(solve("A*"));
};
// The hosted copy also provides the downloadable submission package.
if (location.hostname.endsWith(".chatgpt.site")) byId("files").hidden = false;

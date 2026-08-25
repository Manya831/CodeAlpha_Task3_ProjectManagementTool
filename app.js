let draggedTask = null;
let activeTaskId = null;

function openModal(id){ const m=document.getElementById(id); if(m) m.classList.add("show"); }
function closeModal(id){ const m=document.getElementById(id); if(m) m.classList.remove("show"); }
window.addEventListener("click", e => { if(e.target.classList.contains("modal")) e.target.classList.remove("show"); });

function openTaskModalForStatus(status){
  openModal("taskModal");
  const s=document.getElementById("taskStatus");
  if(s) s.value=status;
}
function dragStart(e){ draggedTask=e.currentTarget; e.dataTransfer.setData("text/plain", draggedTask.dataset.task); }
function allowDrop(e){ e.preventDefault(); e.currentTarget.classList.add("drag-over"); }
async function dropTask(e){
  e.preventDefault();
  document.querySelectorAll(".column").forEach(c=>c.classList.remove("drag-over"));
  const col=e.currentTarget, id=e.dataTransfer.getData("text/plain");
  if(!id || !draggedTask) return;
  const form=new FormData(); form.append("status", col.dataset.status);
  const res=await fetch(`/task/${id}/status`,{method:"POST",body:form});
  const data=await res.json();
  if(data.ok){
    const cards=col.querySelector(".cards");
    const empty=cards.querySelector(".column-empty"); if(empty) empty.remove();
    cards.appendChild(draggedTask);
    updateCounts();
  } else alert(data.error || "Could not move task.");
}
async function updateCounts(){
  document.querySelectorAll(".column").forEach(col=>{
    const status=col.dataset.status;
    const count=col.querySelectorAll(".task-card").length;
    const el=document.getElementById("count-"+status); if(el) el.textContent=count;
  });
}
async function openComments(taskId,title){
  activeTaskId=taskId;
  document.getElementById("commentsTitle").textContent=title;
  document.getElementById("commentsList").innerHTML="<div class='loading'>Loading conversation…</div>";
  openModal("commentsModal");
  const res=await fetch(`/task/${taskId}/comments`);
  const data=await res.json();
  const box=document.getElementById("commentsList");
  if(!data.ok){ box.innerHTML="<p>Unable to load comments.</p>"; return; }
  box.innerHTML=data.comments.length ? data.comments.map(c=>`
    <div class="comment"><span class="avatar">${escapeHtml(c.name[0])}</span><div><b>${escapeHtml(c.name)}</b><small>${escapeHtml(c.created_at)}</small><p>${escapeHtml(c.body)}</p></div></div>
  `).join("") : "<div class='empty-comment'>No comments yet. Start the conversation.</div>";
}
document.addEventListener("DOMContentLoaded",()=>{
  const form=document.getElementById("commentForm");
  if(form) form.addEventListener("submit",async e=>{
    e.preventDefault();
    const body=document.getElementById("commentBody").value.trim(); if(!body) return;
    const fd=new FormData(); fd.append("body",body);
    const res=await fetch(`/task/${activeTaskId}/comment`,{method:"POST",body:fd});
    const data=await res.json();
    if(data.ok){
      const c=data.comment, box=document.getElementById("commentsList");
      if(box.querySelector(".empty-comment")) box.innerHTML="";
      box.insertAdjacentHTML("beforeend",`<div class="comment"><span class="avatar">${escapeHtml(c.name[0])}</span><div><b>${escapeHtml(c.name)}</b><small>${escapeHtml(c.created_at)}</small><p>${escapeHtml(c.body)}</p></div></div>`);
      document.getElementById("commentBody").value="";
    }
  });
});
function escapeHtml(v){return String(v).replace(/[&<>"']/g,m=>({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;","'":"&#039;"}[m]));}

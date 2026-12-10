/* Approved vacancy feed. Only entries merged to data/approved-vacancies.json are displayed. */
(async function(){
  const root=document.getElementById('app');
  if(!root)return;
  try{
    const res=await fetch('data/approved-vacancies.json?ts='+Date.now(),{cache:'no-store'});
    if(!res.ok)throw new Error('feed unavailable');
    const payload=await res.json();
    const rows=Array.isArray(payload.vacancies)?payload.vacancies:[];
    if(!rows.length)return;
    const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const section=document.createElement('section');
    section.className='approved-auto-vacancies';
    section.innerHTML='<div class="job-section-title">🤖 AJ DIGITAL POINT — Approved Daily Updates <span style="float:right">'+rows.length+'</span></div><p class="source-note">ये entries review और approval के बाद प्रकाशित की गई हैं। आवेदन से पहले मूल notification अवश्य पढ़ें।</p><div class="job-grid">'+rows.slice().reverse().map(x=>'<article class="job-card"><h3>'+esc(x.title)+'</h3><div class="meta"><b>Category:</b> '+esc(x.category||'Recruitment')+'<br><b>Region:</b> '+esc(x.state||'Notice में देखें')+'<br><b>Source:</b> '+esc(x.source||'Official source')+'</div><span class="badge">✓ Reviewed for publication</span><div class="actions"><a class="details-btn" href="'+esc(x.official_url)+'" target="_blank" rel="noopener noreferrer">Official Notice / Apply</a></div></article>').join('')+'</div>';
    root.prepend(section);
  }catch(e){console.warn('AJ approved vacancy feed:',e);}
})();
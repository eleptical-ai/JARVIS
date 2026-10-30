/* JARVIS Entertainment Hub: user-supplied lawful media, local playback and local community board. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const STORAGE = 'jarvis-entertainment-v1';
  const COMMUNITY = 'jarvis-community-v1';
  const state = { catalog: [], activeUrl: '', objectUrl: '', subtitleUrl: '', favorites: new Set(), history: [], progress: {}, kids: false };
  const safeText = value => String(value ?? '').slice(0, 500);
  const read = (key, fallback) => { try { return JSON.parse(localStorage.getItem(key) || 'null') ?? fallback; } catch { return fallback; } };
  const write = (key, value) => { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } };
  const validHttpUrl = value => {
    try { const u = new URL(value); return (u.protocol === 'https:' || u.protocol === 'http:') && !u.username && !u.password; }
    catch { return false; }
  };
  const status = message => { const el = $('entstatus'); if (el) el.textContent = message; };
  const escape = value => safeText(value).replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
  function init() {
    if (!$('entertainment-hub')) return;
    const saved = read(STORAGE, {});
    state.catalog = Array.isArray(saved.catalog) ? saved.catalog.filter(item => item && typeof item.title === 'string' && validHttpUrl(item.url)).map(item => ({id:String(item.id || Date.now()+Math.random()),title:item.title.slice(0,120),url:item.url,category:String(item.category || 'Other'),tags:Array.isArray(item.tags)?item.tags.filter(t=>typeof t==='string').slice(0,12):[],addedAt:Number(item.addedAt)||Date.now()})) : [];
    state.favorites = new Set(Array.isArray(saved.favorites) ? saved.favorites : []);
    state.history = Array.isArray(saved.history) ? saved.history.filter(item => item && typeof item.title==='string' && validHttpUrl(item.url)).slice(0,100) : []; state.progress = saved.progress && typeof saved.progress === 'object' ? saved.progress : {};
    state.kids = !!saved.kids;
    renderCatalog(); renderCommunity(); renderHistory();
    $('entadd').addEventListener('click', addCatalogItem);
    $('entsearch').addEventListener('input', renderCatalog);
    $('entcategory').addEventListener('change', renderCatalog);
    $('entkids').checked = state.kids;
    $('entkids').addEventListener('change', e => { state.kids = e.target.checked; persist(); renderCatalog(); status(state.kids ? 'Kids mode enabled: items tagged 18+ / adult are hidden.' : 'Kids mode disabled.'); });
    $('entopenfile').addEventListener('change', openLocalFile);
    $('entplayurl').addEventListener('click', playUrl);
    $('entstop').addEventListener('click', stopPlayback);
    $('entdownload').addEventListener('click', downloadCurrent);
    $('entpost').addEventListener('click', createPost);
    $('entroomfilter').addEventListener('change', renderCommunity);
  }
  function persist() {
    const ok = write(STORAGE, {catalog: state.catalog, favorites: [...state.favorites], history: state.history.slice(0,100), progress: state.progress, kids: state.kids});
    if (!ok) status('Browser storage is full or unavailable. Export important links separately.');
  }
  function addCatalogItem() {
    const title = $('enttitle').value.trim(), url = $('enturl').value.trim(), category = $('entcategoryadd').value;
    const tags = $('enttags').value.split(',').map(x => x.trim().toLowerCase()).filter(Boolean).slice(0,12);
    if (!title) return status('Enter a title.');
    if (!validHttpUrl(url)) return status('Enter a valid public HTTP(S) URL. Local file paths and private credentials are not accepted.');
    if (state.catalog.some(item => item.url === url)) return status('This link is already in your library.');
    state.catalog.unshift({id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random(), title, url, category, tags, addedAt: Date.now()});
    $('enttitle').value = ''; $('enturl').value = ''; $('enttags').value = '';
    persist(); renderCatalog(); status('Added to your personal media library. Use only content you are authorised to access.');
  }
  function visibleItems() {
    const q = $('entsearch').value.trim().toLowerCase(), cat = $('entcategory').value;
    return state.catalog.filter(item => (!state.kids || !item.tags.some(t => ['18+','adult','mature','nsfw'].includes(t))) &&
      (cat === 'all' || item.category === cat) && (!q || (item.title + ' ' + item.tags.join(' ')).toLowerCase().includes(q)));
  }
  function renderCatalog() {
    const list = $('entcatalog'); if (!list) return;
    list.replaceChildren();
    const items = visibleItems();
    $('entcount').textContent = items.length + ' saved link(s)';
    if (!items.length) { const p=document.createElement('p'); p.className='media-note'; p.textContent='Your library is empty. Add a legal stream, podcast, radio or media page URL above.'; list.append(p); return; }
    for (const item of items) {
      const card=document.createElement('article'); card.className='ent-item';
      const title=document.createElement('b'); title.textContent=item.title;
      const meta=document.createElement('span'); meta.textContent=item.category+' · '+item.tags.join(', ');
      const actions=document.createElement('div'); actions.className='media-actions';
      const play=document.createElement('button'); play.className='btn doc-btn'; play.textContent='Play / Open'; play.addEventListener('click',()=>openItem(item));
      const fav=document.createElement('button'); fav.className='btn doc-btn'; fav.textContent=state.favorites.has(item.id)?'★ Saved':'☆ Favourite'; fav.addEventListener('click',()=>{state.favorites.has(item.id)?state.favorites.delete(item.id):state.favorites.add(item.id);persist();renderCatalog();});
      const remove=document.createElement('button'); remove.className='btn doc-btn'; remove.textContent='Remove'; remove.addEventListener('click',()=>{state.catalog=state.catalog.filter(x=>x.id!==item.id);state.favorites.delete(item.id);persist();renderCatalog();});
      actions.append(play,fav,remove); card.append(title,meta,actions); list.append(card);
    }
  }
  function openItem(item) {
    state.activeUrl=item.url;
    const media=$('entplayer'), frame=$('entframe');
    media.pause(); media.removeAttribute('src'); media.load(); frame.hidden=true;
    if(state.subtitleUrl){URL.revokeObjectURL(state.subtitleUrl);state.subtitleUrl='';}
    const trackInput=$('entsubtitle'); if(trackInput) trackInput.value='';
    const ext=(new URL(item.url)).pathname.toLowerCase();
    if (/\.(mp4|webm|ogv|m3u8)(?:$)/.test(ext)) { media.hidden=false; media.src=item.url; media.load(); const resume=Number(state.progress[item.id]||0); if(resume>0) media.addEventListener('loadedmetadata',()=>{if(Number.isFinite(media.duration)&&resume<media.duration)media.currentTime=resume;},{once:true}); media.play().catch(()=>status('Playback blocked or format unsupported. Use Open provider page if available.')); }
    else if (/\.(mp3|m4a|aac|ogg|opus|wav|flac)(?:$)/.test(ext)) { media.hidden=false; media.src=item.url; media.load(); const resume=Number(state.progress[item.id]||0); if(resume>0) media.addEventListener('loadedmetadata',()=>{if(Number.isFinite(media.duration)&&resume<media.duration)media.currentTime=resume;},{once:true}); media.play().catch(()=>status('Audio playback blocked or format unsupported.')); }
    else { media.hidden=true; window.open(item.url,'_blank','noopener,noreferrer'); status('Opened the provider page in a new tab. Playback depends on the provider and browser.'); }
    state.history.unshift({id:item.id,title:item.title,url:item.url,at:Date.now()}); state.history=state.history.slice(0,100); persist(); renderHistory();
  }
  $('entplayer').addEventListener('timeupdate',()=>{const p=$('entplayer');if(state.activeUrl&&!state.activeUrl.startsWith('blob:')&&Number.isFinite(p.currentTime)&&p.currentTime>0){const item=state.catalog.find(x=>x.url===state.activeUrl);if(item){state.progress[item.id]=Math.floor(p.currentTime);if(!state._progressSaveAt||Date.now()-state._progressSaveAt>10000){state._progressSaveAt=Date.now();persist();}}}});
  const subtitleInput=$('entsubtitle'); if(subtitleInput) subtitleInput.addEventListener('change',async()=>{const file=subtitleInput.files&&subtitleInput.files[0];if(!file)return;if(file.size>1000000)return status('Subtitle file exceeds 1 MB.');let text=await file.text();if(file.name.toLowerCase().endsWith('.srt')){text='WEBVTT\\n\\n'+text.replace(/(\d{2}:\d{2}:\d{2}),(\d{3})/g,'$1.$2');}else if(!/^WEBVTT/m.test(text))text='WEBVTT\\n\\n'+text;const blob=new Blob([text],{type:'text/vtt'});if(state.subtitleUrl)URL.revokeObjectURL(state.subtitleUrl);state.subtitleUrl=URL.createObjectURL(blob);const player=$('entplayer');player.querySelectorAll('track').forEach(t=>t.remove());const track=document.createElement('track');track.kind='subtitles';track.label='Subtitles';track.srclang='en';track.src=state.subtitleUrl;track.default=true;player.append(track);status('Subtitles loaded. Enable them from the player captions menu.');});
  function playUrl() {
    const url=$('entquickurl').value.trim();
    if (!validHttpUrl(url)) return status('Enter a valid HTTP(S) media URL.');
    const title=$('entquicktitle').value.trim() || 'External media';
    openItem({id:'external-'+Date.now(),title,url,category:'External',tags:[]});
  }
  function openLocalFile(e) {
    const file=e.target.files && e.target.files[0]; if (!file) return;
    if (!/^(audio|video)\//.test(file.type)) return status('Choose an audio or video file supported by this browser.');
    if (state.objectUrl) URL.revokeObjectURL(state.objectUrl);
    state.objectUrl=URL.createObjectURL(file); state.activeUrl=state.objectUrl;
    const player=$('entplayer'); $('entframe').hidden=true; player.hidden=false; player.src=state.objectUrl; player.load();
    player.play().catch(()=>status('Local media loaded. Press Play to start.'));
    status('Playing local file: '+file.name+'. It stays on this device; it is not uploaded.');
  }
  function stopPlayback() { const player=$('entplayer'); player.pause(); player.removeAttribute('src'); player.load(); if(state.objectUrl){URL.revokeObjectURL(state.objectUrl);state.objectUrl='';} if(state.subtitleUrl){URL.revokeObjectURL(state.subtitleUrl);state.subtitleUrl='';} state.activeUrl=''; status('Playback stopped.'); }
  function downloadCurrent() {
    if (!state.activeUrl || state.activeUrl.startsWith('blob:')) return status('Choose a direct public media URL first. Local file download is managed by your device.');
    const a=document.createElement('a'); a.href=state.activeUrl; a.target='_blank'; a.rel='noopener noreferrer'; a.textContent='Open download source'; a.click();
    status('Opened the source URL. Cross-origin providers may block direct downloads; respect copyright and provider terms.');
  }
  function renderHistory() {
    const el=$('enthistory'); if (!el) return; el.replaceChildren();
    for (const item of state.history.slice(0,12)) { const b=document.createElement('button'); b.className='ent-history'; b.type='button'; b.textContent=item.title; b.addEventListener('click',()=>openItem(item)); el.append(b); }
    if (!state.history.length) el.textContent='Nothing watched yet.';
  }
  function createPost() {
    const room=$('entroom').value, body=$('entposttext').value.trim();
    if (!body) return status('Write a post first.');
    const posts=read(COMMUNITY,[]).filter(p=>p&&typeof p.body==='string'&&typeof p.room==='string'&&Array.isArray(p.comments));
    posts.unshift({id:Date.now()+'-'+Math.random(),room,body,at:Date.now(),likes:0,comments:[]});
    if (!write(COMMUNITY,posts.slice(0,200))) return status('Could not save this post in browser storage.');
    $('entposttext').value=''; renderCommunity(); status('Saved to this browser only. It has not been published or sent to other users.');
  }
  function renderCommunity() {
    const el=$('entposts'); if (!el) return; el.replaceChildren();
    const filter=$('entroomfilter').value, posts=read(COMMUNITY,[]).filter(p=>p&&typeof p.body==='string'&&typeof p.room==='string'&&Array.isArray(p.comments));
    const shown=posts.filter(p=>filter==='all'||p.room===filter);
    if (!shown.length) { const p=document.createElement('p'); p.className='media-note'; p.textContent='No local posts yet. Create a post to start your private, on-device community board.'; el.append(p); return; }
    for (const post of shown) {
      const card=document.createElement('article'); card.className='ent-item';
      const heading=document.createElement('b'); heading.textContent=post.room+' · '+new Date(post.at).toLocaleString();
      const body=document.createElement('p'); body.textContent=post.body;
      const actions=document.createElement('div'); actions.className='media-actions';
      const like=document.createElement('button'); like.className='btn doc-btn'; like.textContent='Like ('+post.likes+')'; like.addEventListener('click',()=>mutatePost(post.id,p=>p.likes++));
      const comment=document.createElement('button'); comment.className='btn doc-btn'; comment.textContent='Comment'; comment.addEventListener('click',()=>{const value=prompt('Write a comment (saved only on this device):');if(value&&value.trim())mutatePost(post.id,p=>p.comments.push({text:value.trim().slice(0,500),at:Date.now()}));});
      const share=document.createElement('button'); share.className='btn doc-btn'; share.textContent='Share'; share.addEventListener('click',()=>{const text=post.room+': '+post.body;if(navigator.share)navigator.share({title:'JARVIS Community',text}).catch(()=>{});else if(navigator.clipboard)navigator.clipboard.writeText(text).then(()=>status('Post copied.'));});
      actions.append(like,comment,share); card.append(heading,body,actions);
      for (const c of (post.comments||[])) { const p=document.createElement('p'); p.className='hint'; p.textContent='↳ '+c.text; card.append(p); }
      el.append(card);
    }
  }
  function mutatePost(id, fn) { const posts=read(COMMUNITY,[]).filter(x=>x&&typeof x.body==='string'&&Array.isArray(x.comments)), p=posts.find(x=>x.id===id); if(!p)return; fn(p); write(COMMUNITY,posts); renderCommunity(); }
  window.addEventListener('beforeunload',()=>{if(state.objectUrl)URL.revokeObjectURL(state.objectUrl); if(state.subtitleUrl)URL.revokeObjectURL(state.subtitleUrl);});
  document.addEventListener('DOMContentLoaded',init); if(document.readyState!=='loading')init();
})();
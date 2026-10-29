/* JARVIS Media & Files Center: local preview and browser-native conversions. */
(() => {
  const input = document.getElementById('mediafile');
  const stage = document.getElementById('mediastage');
  const status = document.getElementById('mediastatus');
  const format = document.getElementById('convertformat');
  const convert = document.getElementById('convertfile');
  const original = document.getElementById('downloadoriginal');
  if (!input || !stage) return;
  let file = null, url = null;
  const note = (s) => { const p=document.createElement('p'); p.className='media-note'; p.textContent=s; stage.replaceChildren(p); };
  const base = (s) => s.replace(/\.[^.]+$/,'').replace(/[\\/]/g,'_').slice(0,120) || 'converted';
  const save = (blob,name) => { const u=URL.createObjectURL(blob),a=document.createElement('a'); a.href=u; a.download=name; a.click(); setTimeout(()=>URL.revokeObjectURL(u),1000); };
  input.addEventListener('change', () => {
    file=input.files && input.files[0]; if(url) URL.revokeObjectURL(url); url=null;
    if(!file){note('Select a file to preview.');return;}
    url=URL.createObjectURL(file); stage.replaceChildren();
    const n=file.name.toLowerCase(),t=file.type||''; let el;
    if(t.startsWith('audio/')){el=document.createElement('audio');el.controls=true;el.src=url;}
    else if(t.startsWith('video/')){el=document.createElement('video');el.controls=true;el.playsInline=true;el.src=url;}
    else if(t.startsWith('image/')){el=document.createElement('img');el.alt='Image preview';el.src=url;}
    else if(t==='application/pdf'||n.endsWith('.pdf')){el=document.createElement('iframe');el.title='PDF preview';el.src=url;}
    else if(/\.(txt|md|csv|json|xml|html|log)$/i.test(n)||t.startsWith('text/')||t==='application/json'){
      el=document.createElement('pre'); const r=new FileReader();r.onload=()=>{el.textContent=String(r.result||'').slice(0,1000000);stage.replaceChildren(el);};r.onerror=()=>note('Could not read file.');r.readAsText(file);return;
    } else {note('Browser preview is unavailable for this format. Download the original or use the document extraction tool below.');}
    if(el)stage.replaceChildren(el);
    status.textContent=file.name+' · '+(file.size/1024).toFixed(1)+' KB. Codec support depends on your browser.';
  });
  original.addEventListener('click',()=>{if(file)save(file,file.name);else status.textContent='Choose a file first.';});
  convert.addEventListener('click',async()=>{
    if(!file){status.textContent='Choose a file first.';return;}
    convert.disabled=true;status.textContent='Converting locally…';
    try {
      const mode=format.value,n=file.name.toLowerCase();
      if(['png','jpeg','webp'].includes(mode)){
        if(!file.type.startsWith('image/'))throw Error('Choose an image for PNG/JPEG/WebP conversion.');
        const img=new Image(),u=URL.createObjectURL(file);img.src=u;await img.decode();
        if(img.naturalWidth*img.naturalHeight>40000000)throw Error('Image exceeds the 40-megapixel safety limit.');
        const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;
        const ctx=canvas.getContext('2d');if(!ctx)throw Error('Canvas conversion unavailable.');
        if(mode==='jpeg'){ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);}ctx.drawImage(img,0,0);URL.revokeObjectURL(u);
        const mime=mode==='jpeg'?'image/jpeg':mode==='webp'?'image/webp':'image/png';
        const blob=await new Promise((res,rej)=>canvas.toBlob(b=>b?res(b):rej(Error('Browser could not encode that format.')),mime,.92));
        save(blob,base(file.name)+'.'+(mode==='jpeg'?'jpg':mode));status.textContent='Image converted and saved locally.';return;
      }
      if(!/\.(txt|md|csv|json|xml|html|log)$/i.test(n)&&!file.type.startsWith('text/')&&file.type!=='application/json')throw Error('Text conversion supports TXT, MD, CSV, JSON, XML, HTML and LOG files.');
      if(file.size>5000000)throw Error('Text conversion limit is 5 MB.');
      let out=await file.text(),ext='txt';
      if(mode==='json'){out=JSON.stringify(JSON.parse(out),null,2);ext='json';}
      if(mode==='csvjson'){
        if(!n.endsWith('.csv'))throw Error('Choose a CSV file for CSV-to-JSON.');
        const rows=[];let row=[],cell='',q=false;
        for(let i=0;i<out.length;i++){const ch=out[i];if(ch==='"'&&q&&out[i+1]==='"'){cell+='"';i++;}else if(ch==='"')q=!q;else if(ch===','&&!q){row.push(cell);cell='';}else if((ch==='\n'||ch==='\r')&&!q){if(ch==='\r'&&out[i+1]==='\n')i++;row.push(cell);if(row.some(x=>x!==''))rows.push(row);row=[];cell='';}else cell+=ch;}
        row.push(cell);if(row.some(x=>x!==''))rows.push(row);if(!rows.length)throw Error('CSV is empty.');
        const heads=rows.shift().map((x,i)=>x.trim()||'column_'+(i+1));out=JSON.stringify(rows.map(r=>Object.fromEntries(heads.map((h,i)=>[h,r[i]??'']))),null,2);ext='json';
      }
      save(new Blob([out],{type:ext==='json'?'application/json;charset=utf-8':'text/plain;charset=utf-8'}),base(file.name)+'.'+ext);
      status.textContent='Converted and saved locally.';
    } catch(e){status.textContent='Conversion failed: '+e.message;} finally{convert.disabled=false;}
  });
})();

/* JARVIS Media & Files Center: browser-local playback, text editing and basic image editing. */
(() => {
  const $ = id => document.getElementById(id);
  const input=$('mediafile'),stage=$('mediastage'),status=$('mediastatus'),format=$('convertformat'),convert=$('convertfile'),original=$('downloadoriginal');
  if(!input||!stage)return;
  let file=null,objectUrl=null,mediaElement=null,imageSource=null,imageRotation=0,imageFlip=false;
  const note=s=>{const p=document.createElement('p');p.className='media-note';p.textContent=s;stage.replaceChildren(p);};
  const base=s=>s.replace(/\.[^.]+$/,'').replace(/[\\/]/g,'_').slice(0,120)||'converted';
  const save=(blob,name)=>{const u=URL.createObjectURL(blob),a=document.createElement('a');a.href=u;a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),1500);};
  const editor=$('mediaeditor'),editResult=$('fileeditresult');
  const showResult=s=>{editResult.textContent=s;};
  const getExt=name=>(name.match(/\.([^.]+)$/)||[])[1]?.toLowerCase()||'txt';
  const textTypes=/\.(txt|md|csv|json|xml|html|log|vtt|srt)$/i;
  function attachPlayer(el){
    mediaElement=el;$('playbacktools').hidden=false;$('playerpanel').hidden=false;
    el.addEventListener('timeupdate',()=>{if(Number.isFinite(el.duration)&&el.duration>0)$('seekmedia').value=String(el.currentTime/el.duration*100);});
    el.addEventListener('error',()=>{status.textContent='This media format or codec could not be played by the current browser.';});
  }
  function drawImage(){
    if(!imageSource)return;
    const canvas=$('imagecanvas'),ctx=canvas.getContext('2d');if(!ctx)return;
    const w=imageSource.naturalWidth,h=imageSource.naturalHeight,side=imageRotation%180!==0;
    canvas.width=side?h:w;canvas.height=side?w:h;
    ctx.save();ctx.translate(canvas.width/2,canvas.height/2);ctx.rotate(imageRotation*Math.PI/180);ctx.scale(imageFlip?-1:1,1);
    ctx.filter='brightness('+$('brightnessmedia').value+'%) contrast('+$('contrastmedia').value+'%) saturate('+$('saturatemedia').value+'%)';
    ctx.drawImage(imageSource,-w/2,-h/2,w,h);ctx.restore();canvas.hidden=false;
    const preview=document.createElement('canvas');preview.width=canvas.width;preview.height=canvas.height;
    preview.getContext('2d').drawImage(canvas,0,0);preview.style.maxWidth='100%';preview.style.maxHeight='440px';
    stage.replaceChildren(preview);
  }
  input.addEventListener('change',async()=>{
    file=input.files&&input.files[0];if(objectUrl)URL.revokeObjectURL(objectUrl);objectUrl=null;mediaElement=null;imageSource=null;
    $('playbacktools').hidden=true;$('playerpanel').hidden=true;$('imagepanel').hidden=true;stage.replaceChildren();
    if(!file){note('Select a file to preview.');return;}
    if(file.size>1000000000){note('This file exceeds the 1 GB browser-preview safety limit.');status.textContent='File too large for this preview.';return;}
    objectUrl=URL.createObjectURL(file);const name=file.name.toLowerCase(),type=file.type||'';let el;
    if(type.startsWith('audio/')){el=document.createElement('audio');el.controls=true;el.preload='metadata';el.src=objectUrl;attachPlayer(el);}
    else if(type.startsWith('video/')){el=document.createElement('video');el.controls=true;el.preload='metadata';el.playsInline=true;el.src=objectUrl;attachPlayer(el);}
    else if(type.startsWith('image/')){
      imageSource=new Image();imageSource.onload=()=>{imageRotation=0;imageFlip=false;['brightnessmedia','contrastmedia','saturatemedia'].forEach(id=>$(id).value='100');$('imagepanel').hidden=false;drawImage();};
      imageSource.onerror=()=>note('Could not decode this image in the browser.');imageSource.src=objectUrl;
    }else if(type==='application/pdf'||name.endsWith('.pdf')){el=document.createElement('iframe');el.title='PDF preview';el.src=objectUrl;}
    else if(textTypes.test(name)||type.startsWith('text/')||type==='application/json'){
      if(file.size>5000000){note('Text preview/edit limit is 5 MB.');status.textContent='Text file exceeds the editor limit.';return;}
      try{const text=await file.text();editor.value=text;showResult('Loaded '+file.name+' into the editor. Edit it below and choose Save edited copy.');el=document.createElement('pre');el.textContent=text.slice(0,1000000);}catch{note('Could not read this text file.');return;}
    }else{note('No built-in preview for this file type. Download the original or try a compatible browser format.');}
    if(el)stage.replaceChildren(el);
    status.textContent=file.name+' · '+(file.size/1024).toFixed(1)+' KB. Local preview only; browser codec support varies.';
  });
  original.addEventListener('click',()=>{if(file)save(file,file.name);else status.textContent='Choose a file first.';});
  $('playpause').addEventListener('click',()=>{if(!mediaElement)return;if(mediaElement.paused)mediaElement.play().catch(()=>status.textContent='Playback was blocked or this codec is unsupported.');else mediaElement.pause();});
  $('fullscreenmedia').addEventListener('click',()=>{const target=mediaElement||stage;if(target.requestFullscreen)target.requestFullscreen().catch(()=>status.textContent='Fullscreen is unavailable.');});
  $('pipmedia').addEventListener('click',async()=>{if(!mediaElement||!mediaElement.requestPictureInPicture){status.textContent='Picture-in-Picture is not supported for this media/browser.';return;}try{await mediaElement.requestPictureInPicture();}catch{status.textContent='Picture-in-Picture could not be started.';}});
  $('seekmedia').addEventListener('input',()=>{if(mediaElement&&Number.isFinite(mediaElement.duration))mediaElement.currentTime=Number($('seekmedia').value)/100*mediaElement.duration;});
  $('speedmedia').addEventListener('change',()=>{if(mediaElement)mediaElement.playbackRate=Number($('speedmedia').value);});
  $('volumemedia').addEventListener('input',()=>{if(mediaElement)mediaElement.volume=Number($('volumemedia').value);});
  $('loopmedia').addEventListener('change',()=>{if(mediaElement)mediaElement.loop=$('loopmedia').checked;});
  $('subtitlefile').addEventListener('change',async()=>{
    if(!mediaElement||mediaElement.tagName!=='VIDEO'){status.textContent='Open a video before loading subtitles.';return;}
    const f=$('subtitlefile').files[0];if(!f)return;if(f.size>1000000){status.textContent='Subtitle file must be under 1 MB.';return;}
    try{let text=await f.text();if(f.name.toLowerCase().endsWith('.srt'))text='WEBVTT\n\n'+text.replace(/^(\d+)\s*\n/gm,'').replace(/,/g,'.');if(!text.trimStart().startsWith('WEBVTT'))text='WEBVTT\n\n'+text;
      const track=document.createElement('track');track.kind='subtitles';track.label=f.name;track.srclang='en';track.default=true;track.src=URL.createObjectURL(new Blob([text],{type:'text/vtt'}));mediaElement.appendChild(track);status.textContent='Subtitle track loaded; use the video captions menu if available.';
    }catch{status.textContent='Could not load subtitles.';}
  });
  ['brightnessmedia','contrastmedia','saturatemedia'].forEach(id=>$(id).addEventListener('input',drawImage));
  $('rotatemedia').addEventListener('click',()=>{imageRotation=(imageRotation+90)%360;drawImage();});
  $('flipmedia').addEventListener('click',()=>{imageFlip=!imageFlip;drawImage();});
  $('resetimagemedia').addEventListener('click',()=>{imageRotation=0;imageFlip=false;['brightnessmedia','contrastmedia','saturatemedia'].forEach(id=>$(id).value='100');drawImage();});
  $('saveimagemedia').addEventListener('click',()=>{if(!imageSource)return;const c=$('imagecanvas');c.toBlob(b=>{if(b)save(b,base(file.name)+'.png');else status.textContent='Could not export edited image.';},'image/png');});
  convert.addEventListener('click',async()=>{
    if(!file){status.textContent='Choose a file first.';return;}convert.disabled=true;status.textContent='Converting locally…';
    try{
      const mode=format.value,name=file.name.toLowerCase();
      if(['png','jpeg','webp'].includes(mode)){
        if(!file.type.startsWith('image/'))throw Error('Choose an image for PNG/JPEG/WebP conversion.');
        const img=new Image(),u=URL.createObjectURL(file);img.src=u;await img.decode();if(img.naturalWidth*img.naturalHeight>40000000)throw Error('Image exceeds the 40-megapixel safety limit.');
        const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;const ctx=canvas.getContext('2d');if(!ctx)throw Error('Canvas conversion unavailable.');
        if(mode==='jpeg'){ctx.fillStyle='#fff';ctx.fillRect(0,0,canvas.width,canvas.height);}ctx.drawImage(img,0,0);URL.revokeObjectURL(u);
        const mime=mode==='jpeg'?'image/jpeg':mode==='webp'?'image/webp':'image/png';const blob=await new Promise((res,rej)=>canvas.toBlob(b=>b?res(b):rej(Error('Browser could not encode that format.')),mime,.92));
        save(blob,base(file.name)+'.'+(mode==='jpeg'?'jpg':mode));status.textContent='Image converted and saved locally.';return;
      }
      if(!textTypes.test(name)&&!file.type.startsWith('text/')&&file.type!=='application/json')throw Error('Text conversion supports TXT, MD, CSV, JSON, XML, HTML and LOG files.');
      if(file.size>5000000)throw Error('Text conversion limit is 5 MB.');let out=await file.text(),ext='txt';
      if(mode==='json'){out=JSON.stringify(JSON.parse(out),null,2);ext='json';}
      if(mode==='csvjson'){
        if(!name.endsWith('.csv'))throw Error('Choose a CSV file for CSV-to-JSON.');
        const rows=[];let row=[],cell='',q=false;for(let i=0;i<out.length;i++){const ch=out[i];if(ch==='"'&&q&&out[i+1]==='"'){cell+='"';i++;}else if(ch==='"')q=!q;else if(ch===','&&!q){row.push(cell);cell='';}else if((ch==='\n'||ch==='\r')&&!q){if(ch==='\r'&&out[i+1]==='\n')i++;row.push(cell);if(row.some(x=>x!==''))rows.push(row);row=[];cell='';}else cell+=ch;}
        row.push(cell);if(row.some(x=>x!==''))rows.push(row);if(!rows.length)throw Error('CSV is empty.');const heads=rows.shift().map((x,i)=>x.trim()||'column_'+(i+1));out=JSON.stringify(rows.map(r=>Object.fromEntries(heads.map((h,i)=>[h,r[i]??'']))),null,2);ext='json';
      }
      if(mode==='txt'){out=await file.text();ext='txt';}
      save(new Blob([out],{type:ext==='json'?'application/json;charset=utf-8':'text/plain;charset=utf-8'}),base(file.name)+'.'+ext);status.textContent='Converted and saved locally.';
    }catch(e){status.textContent='Conversion failed: '+e.message;}finally{convert.disabled=false;}
  });
  $('boldtext').addEventListener('click',()=>{const s=editor.selectionStart,e=editor.selectionEnd;editor.setRangeText('**'+editor.value.slice(s,e||s)+'**',s,e,'select');editor.focus();});
  $('headingtext').addEventListener('click',()=>{const s=editor.selectionStart;editor.setRangeText('# ',s,s,'end');editor.focus();});
  $('previewtext').addEventListener('click',()=>{const p=document.createElement('pre');p.textContent=editor.value.slice(0,1000000);stage.replaceChildren(p);showResult('Plain-text preview shown in the preview panel. HTML is displayed as text, not executed.');});
  $('saveeditedtext').addEventListener('click',()=>{const ext=file?getExt(file.name):'txt';const mime=ext==='json'?'application/json;charset=utf-8':ext==='csv'?'text/csv;charset=utf-8':'text/plain;charset=utf-8';save(new Blob([editor.value],{type:mime}),base(file?file.name:'jarvis-document')+'-edited.'+ext);showResult('Saved an edited copy. Original file was not modified.');});
  $('formatjson').addEventListener('click',()=>{try{editor.value=JSON.stringify(JSON.parse(editor.value),null,2);showResult('JSON formatted successfully.');}catch(e){showResult('Invalid JSON: '+e.message);}});
  $('validatejson').addEventListener('click',()=>{try{JSON.parse(editor.value);showResult('Valid JSON.');}catch(e){showResult('Invalid JSON: '+e.message);}});
  $('csvpreview').addEventListener('click',()=>{const lines=editor.value.split(/\r?\n/).filter(Boolean).slice(0,100);const rows=lines.map(line=>line.split(','));const table=document.createElement('table');table.style.cssText='width:100%;border-collapse:collapse;display:block;overflow:auto;max-height:280px';rows.forEach((row,i)=>{const tr=document.createElement('tr');row.forEach(cell=>{const td=document.createElement(i===0?'th':'td');td.textContent=cell;td.style.cssText='border:1px solid #35506f;padding:6px;text-align:left';tr.appendChild(td);});table.appendChild(tr);});stage.replaceChildren(table);showResult('CSV preview limited to the first 100 rows. Simple comma-separated preview; quoted CSV fields may need a dedicated spreadsheet application.');});
  $('newdocument').addEventListener('click',()=>{editor.value='# New JARVIS document\n\nStart writing here…\n';showResult('New text/Markdown document ready.');editor.focus();});
  $('newspreadsheet').addEventListener('click',()=>{editor.value='Column A,Column B,Column C\n,,,\n';showResult('New CSV sheet template ready. Edit as CSV and save the edited copy.');editor.focus();});
  $('newpresentation').addEventListener('click',()=>{editor.value='# Presentation title\n\n## Slide 1 — Introduction\n- Key point\n- Supporting detail\n\n## Slide 2 — Main idea\n- Key point\n- Supporting detail\n\n## Slide 3 — Summary\n- Conclusion\n- Next steps\n';showResult('Slide outline created in Markdown. This creates an outline, not a .pptx file.');editor.focus();});
})();

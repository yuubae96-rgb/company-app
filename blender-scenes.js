function installBlenderScenes(w) {
  const d=w.document, result=d.getElementById('result');
  if(!result)return;
  const style=d.createElement('style');
  style.textContent=`
    .bl3{margin:10px 0;border:1px solid #bad6df;border-radius:12px;background:#f0f8fb;color:#153c50;padding:12px;font-size:14px;line-height:1.6}
    .bl3 summary{cursor:pointer;font-weight:800}
    .bl3 button,.bl3 select,.bl3 input{width:100%;padding:10px;margin:5px 0;border:1px solid #aec8d4;background:white;color:#16384b;border-radius:9px;font-size:16px}
    .bl3 button{cursor:pointer;font-weight:700}
    .bl3 button:first-of-type{background:#006575;color:white}
    .bl3 button:disabled{opacity:.55}
    .bl3 small,.bl3 output{display:block;margin:5px 0}
    .bl3 details{margin-top:10px}
    .bl3 code{display:block;user-select:all;overflow-wrap:anywhere;background:#fff;padding:8px}
  `;

  let code='',busy=false;
  const original=w.syncSceneVideoPreview;
  w.syncSceneVideoPreview=(scene,time,paused)=>{
    const v=d.querySelector('video.map-live-preview');
    if(v?.dataset.source===scene.video && Number.isFinite(v.duration)&&v.duration>0)time%=v.duration;
    original?.(scene,time,paused);
  };
  function add(row){
    const pic=row.querySelector('.pic');
    if(!pic||row.querySelector('.bl3-host'))return;
    const box=d.createElement('details');
    box.className='bl3';
    box.innerHTML=`<summary>Blender 3D　動く断面図・動画を追加</summary>
      <small>音声と字幕を残し、この場面の映像を差し替えます。短い動画は音声に合わせて繰り返します。</small>
      <button type="button" data-demo>ピストンの断面を使う（縦型・2秒）</button>
      <button type="button" data-file>端末から動画を選ぶ</button>
      <input type="file" hidden accept="video/mp4,video/webm,video/quicktime">
      <small>元の動画の音は使いません。横長の作品には横長の素材がおすすめです。</small>
      <details><summary>PCのBlenderでピストンを生成</summary>
        <small>同じPCのブラウザとBlender 4.3で使用します。Windowsでは下のファイルをダウンロードし、保存先でPowerShellを開いて次のコマンドを実行してください。終了は Ctrl+C です。</small>
        <a download="blender-piston.py" href="./blender-piston.py">連携ファイルを保存</a>
        <code>&amp; "C:\\Program Files\\Blender Foundation\\Blender 4.3\\blender.exe" --background --factory-startup --python .\\blender-piston.py</code>
        <small>インストール先が違う場合はパスを変更してください。ローカル接続の許可を求められた場合は接続先が127.0.0.1であることを確認してください。</small>
        <label>Blender 3D code<input data-code autocomplete="off" autocapitalize="off" maxlength="12" placeholder="起動時の12文字"></label>
        <label>カメラ<select data-view><option value="front">正面</option><option value="right">右斜め</option><option value="left">左斜め</option></select></label>
        <label>1回転の時間<select data-speed><option>1</option><option selected>2</option><option>3</option></select>秒</label>
        <button type="button" data-render>選択中の動画形式で生成して挿入</button>
      </details>
      <output aria-live="polite"></output>`;
    // Keep transient local credentials and controls out of indexed draft forms.
    const host=d.createElement('div');
    host.className='bl3-host';
    const shadow=host.attachShadow({mode:'open'});
    shadow.append(style.cloneNode(true),box);
    pic.after(host);
    const q=sel=>box.querySelector(sel),msg=q('output');
    box.ontoggle=()=>{if(box.open&&code&&!q('[data-code]').value)q('[data-code]').value=code};
    async function insert(getBlob){
      if(busy){msg.textContent='ほかの3D素材の処理が終わるまでお待ちください。';return}
      if(row.dataset.imageGenerating==='1'||d.getElementById('exportVideo')?.dataset.exportBusy==='1'){msg.textContent='生成・書き出しが終わるまでお待ちください。';return}
      const before=pic.dataset.image,video=pic.dataset.video;
      if((before||video)&&!w.confirm('この場面の画像・動画を差し替えますか？'))return;
      busy=true;
      box.querySelectorAll('button').forEach(b=>b.disabled=true);
      let url;
      try{
        msg.textContent='動画を準備中…';
        const blob=await getBlob();
        if(!blob?.size||blob.size>500*1024*1024)throw Error('500MB以内の動画を選んでください。');
        url=w.URL.createObjectURL(blob);
        const v=await w.loadMapSceneVideo(url).catch(()=>{throw Error('動画を読み込めません。H.264形式のMP4をお試しください。')});
        const canvas=d.createElement('canvas');
        canvas.width=480;canvas.height=Math.max(1,Math.round(480*v.videoHeight/v.videoWidth));
        canvas.getContext('2d').drawImage(v,0,0,canvas.width,canvas.height);
        const poster=canvas.toDataURL('image/jpeg',.85);
        if(!row.isConnected||!row.contains(pic)||before!==pic.dataset.image||video!==pic.dataset.video)throw Error('処理中に場面が変わりました。再度お試しください。');
        const i=[...d.querySelectorAll('.scene')].indexOf(row);
        if(i<0||d.getElementById('pic'+i)!==pic)throw Error('場面を確認してください。');
        w.setSceneMapVideo(i,url,poster);
        url=null;
        delete row.dataset.animatedExplainer;
        delete row.dataset.animatedExplainerAudio;
        pic.querySelector('video').loop=true;
        msg.textContent='挿入しました。'+v.videoWidth+' × '+v.videoHeight+' ／ '+v.duration.toFixed(1)+'秒。再生ボタンで確認できます。';
        v.removeAttribute('src');v.load();
        pic.dispatchEvent(new w.Event('change',{bubbles:true}));
      }catch(e){msg.textContent=e.message}
      finally{if(url)w.URL.revokeObjectURL(url);busy=false;box.querySelectorAll('button').forEach(b=>b.disabled=false)}
    }
    q('[data-demo]').onclick=()=>insert(async()=>{
      const r=await w.fetch('./blender-piston.mp4');
      if(!r.ok)throw Error('見本を取得できませんでした。再読み込みしてください。');
      return r.blob();
    });
    const input=q('[type=file]');
    q('[data-file]').onclick=()=>input.click();
    input.onchange=()=>{const file=input.files[0];input.value='';if(file)insert(()=>file)};
    q('[data-render]').onclick=()=>insert(async()=>{
      code=q('[data-code]').value.trim().toLowerCase();
      if(!/^[a-f0-9]{12}$/.test(code))throw Error('起動時に表示された12文字を入力してください。');
      msg.textContent='Blenderで48コマを描画中です。この画面を開いたままお待ちください。';
      const controller=new AbortController(),timer=setTimeout(()=>controller.abort(),600000);
      try{
        const r=await w.fetch('http://127.0.0.1:18763/piston',{method:'POST',credentials:'omit',redirect:'error',signal:controller.signal,
          headers:{'Content-Type':'application/json','X-Blender-Code':code},
          body:JSON.stringify({view:q('[data-view]').value,seconds:q('[data-speed]').value,portrait:d.getElementById('videoFormat')?.value==='9:16'})});
        if(!r.ok)throw Error('生成に失敗しました。Blenderの画面を確認してください。');
        return await r.blob();
      }catch(e){if(e.name==='TypeError'||e.name==='AbortError')throw Error('接続できません。PCのBlenderの起動、接続コード、ブラウザのローカル接続許可を確認してください。');throw e}
      finally{clearTimeout(timer)}
    });
  }
  const scan=()=>result.querySelectorAll('.scene').forEach(add);
  new MutationObserver(scan).observe(result,{childList:true,subtree:true});scan();
}

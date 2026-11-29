
(()=>{
 const dialog=document.getElementById('notizfenster'),field=document.getElementById('notiztext'),heading=document.getElementById('notizkopf'),status=document.getElementById('notizstatus');
 const prefix='soes.mueller.sprechernotizen.folie.',drafts=new Map();let key='',opener=null;
 document.querySelectorAll('.sprechblase').forEach(button=>button.addEventListener('click',e=>{
   e.stopPropagation();opener=button;const n=button.dataset.folie;key=prefix+n;heading.textContent='Sprechernotizen · Folie '+n;
   let saved='';let msg='Notizen werden in diesem Browser für diese Datei gespeichert.';
   try{saved=localStorage.getItem(key)??''}catch{msg='Browserspeicher nicht verfügbar. Notizen bleiben nur bis zum Schließen der Präsentation erhalten.'}
   field.value=drafts.get(key)??saved;status.textContent=msg;dialog.showModal();field.focus();field.scrollTop=0;
 }));
 field.addEventListener('input',()=>{drafts.set(key,field.value);try{localStorage.setItem(key,field.value);status.textContent='In diesem Browser gespeichert.'}catch{status.textContent='Nicht dauerhaft gespeichert. Bitte den Text vor dem Schließen der Präsentation kopieren.'}});
 dialog.addEventListener('close',()=>{opener?.focus()});
})();

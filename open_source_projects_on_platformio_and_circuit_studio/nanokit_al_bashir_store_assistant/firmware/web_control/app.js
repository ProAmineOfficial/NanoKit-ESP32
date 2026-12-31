// © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
// SPDX-License-Identifier: AGPL-3.0-only
//
// Al-Bashir Web Control.
//
// Part 1 is the owner's Arabic demonstration "اكتشف البشير": a written dialogue, a shop with invented products, a
// simulated base, an owner's page and the power paths. It needs no robot and no network, keeps nothing after the
// page is closed and sends nothing anywhere. The header says "عرض تجريبي" while one of its pages is open.
//
// Part 2 adds the two live sections:
//   "اسأل البشير"  a typed question goes to the local gateway on the shop's computer (POST api/ask) when this page
//                  is served by it; otherwise the page answers from the reviewed sentences and the demonstration.
//   "الجهاز"       what the board reports about itself (GET api/state), and a few named actions for the signed-in owner.
// Rules of Part 2: a reading is shown as the board sent it, with its age; an answer is shown as text and is never
// turned into a command; the owner's code or password is kept in this page's memory only and never stored.

/* ======================================== Part 1: the demonstration ======================================== */
const original=[["شكون اللي اخترعك يا بشير؟", "برو أمين هو اللي اخترعني! تعرفه؟"], ["شكون هو برو أمين؟", "برو أمين هو أمين سعود ابن البشير، مؤسّس شركة Pro_Amine LLC. هو اللي صمّمني وخلّاني نعاونكم هنا في المحل."], ["وواش يدير أمين بالضبط؟", "يطوّر منظومات تكنولوجية، أو كيما نقولو «إيكوسيستم». يعني يصمّم اللوحة الإلكترونية ويطوّر معاها البرامج والأدوات اللي تساعد الطلبة والمهندسين يبنوا مشاريعهم. نعطيك مثال منّي أنا؟"], ["إيه، عطيني مثال.", "شوف، كي تقرّب منّي، الحسّاس يقيس المسافة ولوحة NanoKit ESP32 اللي صمّمها أمين تتحكّم في حركة راسي. وفي Circuit Studio تقدر تشوف كيفاش الحسّاس مربوط باللوحة، وتتبع الكود اللي يحرّكني."], ["وواش من مشاريع أخرى عنده؟", "من مشاريعه Git Architecture Diagram، يساعدك تفهم كيفاش يتنظّم الكود داخل مشروع على GitHub. وراه يطوّر UMT Platform، والهدف منها تكتب برنامج واحد وتستهدف بيه أنواع مختلفة من المتحكّمات والمعالجات. تحب نوريك كيفاش نخدم ولا نرجعوا نختاروا هديّة؟"]];
// Small helpers: an element by its id, and a new element with text and a class.
const el=id=>document.getElementById(id), node=(tag,str,cls)=>{const n=document.createElement(tag);if(str!==undefined)n.textContent=str;if(cls)n.className=cls;return n};
const langs=['ar-DZ','ar','fr','en'];
let lang=0,tab=0,current=0,active=null,budget=false,mode='rest',supply=0;
const L=arr=>arr[lang], answer=(id,text)=>{const a=el(id);a.lang=langs[lang];a.dir=lang<2?'rtl':'ltr';a.textContent=text};
// The reviewed dialogue: a greeting and five questions about the creator, in the four languages of the robot.
// The same sentences are in resources/reviewed/creator_profile.json; a repository test compares the two.
const questions=[
[['السلام عليكم','وعليكم السلام ورحمة الله، مرحبا بيك! أنا البشير، نعاونك في المحل. تحب نهدروا بالدارجة، بالفصحى، بالفرنسية ولا بالإنجليزية؟'],...original],
[['السلام عليكم','وعليكم السلام ورحمة الله. أهلاً بك! أنا البشير، مساعد المتجر. بأي لغة تحب أن نكمل؟'],['من هو مخترعك؟','مخترعي هو برو أمين. هل تعرفه؟'],['من هو برو أمين؟','هو أمين سعود ابن البشير، مؤسّس شركة Pro_Amine LLC. صمّمني لمساعدة أصحاب المتاجر وزبائنهم.'],['ماذا يطوّر أمين؟','يطوّر منظومة NanoKit التي تجمع بين اللوحات الإلكترونية والبرمجيات وأدوات التعليم. هل تريد أن أريك كيف تعمل معاً؟'],['أعطني مثالاً.','حين تقترب، يقيس حساس المسافة بُعدك، ثم توجّه لوحة NanoKit ESP32 محرّك رأسي. يمكنك تتبّع التوصيلات والكود في Circuit Studio.'],['وما أبرز مشاريعه؟','من مشاريعه Git Architecture Diagram لفهم بنية المشاريع البرمجية. ويطوّر UMT Platform لتسهيل كتابة برنامج واحد لعدّة متحكّمات ومعالجات.']],
[['Bonjour !','Bonjour et bienvenue ! Je suis Al-Bashir, votre assistant en magasin. Dans quelle langue souhaitez-vous continuer ?'],['Qui t’a inventé ?','C’est Pro Amine ! Vous le connaissez ?'],['Qui est Pro Amine ?','C’est Amine Saoud ibn al-Bashir, fondateur de Pro_Amine LLC. Il m’a conçu pour aider les commerçants et leurs clients.'],['Que développe-t-il ?','Il développe l’écosystème NanoKit. Il conçoit des cartes électroniques, des logiciels et des outils pédagogiques pour les étudiants et les ingénieurs.'],['Un exemple ?','Quand vous approchez, le capteur mesure la distance. La carte NanoKit ESP32 commande le servomoteur de ma tête. Circuit Studio montre le câblage et le code.'],['Quels sont ses autres projets ?','Git Architecture Diagram aide à comprendre la structure d’un projet logiciel. Il développe aussi UMT Platform pour utiliser un même programme sur plusieurs architectures.']],
[['Hello!','Welcome! I’m Al-Bashir, your store assistant. Which language would you like to use?'],['Who invented you?','Pro Amine invented me. Have you heard of him?'],['Who is Pro Amine?','He is Amine Saoud ibn al-Bashir, the founder of Pro_Amine LLC. He designed me to help shopkeepers and customers.'],['What does he develop?','He develops the NanoKit ecosystem, bringing development boards, software and learning tools together for students and engineers.'],['How does that work?','When you approach, my sensor measures the distance. The NanoKit ESP32 controls my head servo. Circuit Studio shows the wiring and the code behind that movement.'],['What else has he worked on?','Git Architecture Diagram helps people understand software projects. He is also developing UMT Platform so one program can target different microcontroller and processor architectures.']]
];
const steps=['الترحيب','من اخترعك؟','من هو برو أمين؟','ماذا يطوّر؟','كيف تعمل؟','ما أبرز مشاريعه؟'];
// The robot drawing: a face number, a caption, a few labels, a movement and a lean of the base.
const stage=el('stage');
function face(f,caption,badges=[],move='',tilt=0){
 stage.dataset.face=String(f);stage.dataset.move=move;stage.style.setProperty('--tilt',tilt+'deg');stage.style.setProperty('--look',Math.max(-15,Math.min(15,-tilt))+'px');
 el('caption').textContent=caption;stage.setAttribute('aria-label','محاكاة البشير · '+caption);
 el('path').replaceChildren(...badges.map(t=>node('span',t)));
}
steps.forEach((s,i)=>{const b=node('button');b.title=s;b.setAttribute('aria-label',s);b.onclick=()=>show(i);el('track').append(b)});
// Page 1, "اكتشف البشير": one scene of the dialogue.
function show(i){
 current=i;const [q,r]=questions[lang][i];answer('ask',q);answer('reply',r);
 el('count').textContent='المشهد '+(i+1)+' من '+steps.length;
 el('next').textContent=i===5?'العودة للمتجر':steps[i+1]+'  ←';el('prev').disabled=!i;el('reset').disabled=!i;el('store').hidden=i===5;
 Array.from(el('track').children).forEach((b,j)=>{b.classList.toggle('seen',j<i);b.setAttribute('aria-current',String(i===j))});
 face([0,1,2,0,3,4][i],['البشير · مساعد المتجر','ابتكار برو أمين','أمين سعود ابن البشير','من اللوحة إلى البرنامج','حركة توضيحية للرأس','مشاريع برو أمين'][i],i===4?['HC-SR04','NanoKit ESP32','Servo']:i===5?['Git Architecture Diagram','UMT Platform']:['حوار مكتوب','من دون ميكروفون']);
}
// Opens one of the seven sections. Sections 0 to 4 are the demonstration, 5 and 6 are live (Part 2).
function go(n){
 tab=n;for(let i=0;i<7;i++){el('page'+i).hidden=i!==n;el('tab'+i).setAttribute('aria-pressed',String(i===n))}
 if(n===0)show(current);
 if(n===1)shop();
 if(n===2)motion(mode);
 if(n===3){inventory();face(2,'واجهة المالك التجريبية',['بيانات مؤقتة','تجربة محلية'])}
 if(n===4)power(supply);
 if(n===5)talk();
 if(n===6)device();
 modeLabel();
}
for(let n=0;n<7;n++)el('tab'+n).onclick=()=>go(n);
el('language').onchange=e=>{lang=Number(e.target.value);go(tab)};
el('next').onclick=()=>current<5?show(current+1):go(1);el('prev').onclick=()=>show(Math.max(0,current-1));el('reset').onclick=()=>show(0);
el('store').onclick=()=>go(1);el('creator').onclick=()=>{current=1;go(0)};
// The demonstration shop: four invented products with the nine columns of a stock file.
const fields='sku,name_ar,name_fr,name_en,price,currency,qty,reorder_at,shelf'.split(',');
const fixtures=[
 ['CAR-01','سيارة حمراء','Voiture rouge','Red car',1500,'DZD',4,3,'A1'],
 ['PUZ-02','لعبة تركيب','Jeu de construction','Building set',1800,'DZD',2,2,'B2'],
 ['TRN-03','قطار صغير','Petit train','Toy train',2200,'DZD',0,2,'C1'],
 ['ROB-04','روبوت صغير','Petit robot','Mini robot',3500,'DZD',6,2,'D4']
];
let products=fixtures.map(row=>row.slice()),events=[],pending=null,generation=0;
const clean=s=>s.normalize('NFKD').toLowerCase().replace(/[\u0300-\u036f\u064B-\u065F]/g,'').replace(/ة/g,'ه').trim();
const product=r=>r[[1,1,2,3][lang]],cost=r=>r[4]+' '+(r[5]==='DZD'&&lang<2?'دج':r[5]);
// Page 2, the customer's assistant: search by name, answer with price and shelf, never with a quantity.
function shop(){
 const query=clean(el('query').value);let visible=products.filter(r=>(!query||r.slice(0,4).some(t=>clean(t).includes(query)))&&(!budget||(r[5]==='DZD'&&r[4]<2000&&r[6]>0)));
 el('budget').setAttribute('aria-pressed',String(budget));
 if(!visible.some(r=>r[0]===active))active=visible[0]?.[0]||null;
 const selected=visible.find(r=>r[0]===active);el('items').replaceChildren();
 for(const row of visible){
  const b=node('button',product(row));b.dir=lang<2?'rtl':'ltr';b.lang=langs[lang];b.setAttribute('aria-pressed',String(active===row[0]));
  b.append(node('small',row[6]?cost(row):L(['ماكاش حالياً','غير متوفر','Indisponible','Out of stock']),row[6]?'':'out'));
  b.onclick=()=>{active=row[0];const pos=el('items').scrollTop;shop();el('items').scrollTop=pos;Array.from(el('items').children).find(x=>x.getAttribute('aria-pressed')==='true')?.focus({preventScroll:true})};el('items').append(b)
 }
 if(!selected){answer('answer',L(['ما لقيتش حاجة مطابقة. جرّب اسم آخر.','لم أجد منتجاً مطابقاً. هل تريد البحث باسم آخر؟','Aucun produit correspondant. Essayez un autre nom.','No matching item. Try another name.']));face(1,'لا توجد نتيجة مطابقة');return}
 let r=selected,n=product(r),p=cost(r),s=r[8];
 answer('answer',r[6]?L([n+'؟ راه متوفّر بـ '+p+'، تلقاه في الرف '+s+'.',n+' متاح بسعر '+p+' في الرف '+s+'.',n+' est disponible à '+p+', au rayon '+s+'.',n+' is available for '+p+' on shelf '+s+'.']):L([n+' ما راهوش متوفّر حالياً. تحب نشوف لك بديل؟',n+' غير متوفر حالياً. هل تريد بديلاً؟',n+' est indisponible. Souhaitez-vous une alternative ?',n+' is out of stock. Would you like an alternative?']));
 face(r[6]?0:1,'البشير · مساعد الزبون',r[6]?['الرف '+s,cost(r)]:['غير متوفر']);
}
el('find').onsubmit=e=>{e.preventDefault();active=null;shop()};el('query').oninput=()=>{active=null;shop()};
el('budget').onclick=()=>{budget=!budget;el('query').value='';active=null;shop()};
el('all').onclick=()=>{budget=false;el('query').value='';active=null;shop()};
// Page 4, the owner's demonstration: a product is fine (0), low (1) or empty (2), and a change gives a notice.
function state(row){return row[6]===0?2:row[6]<=row[7]?1:0}
function notify(msg){events.unshift(msg);events=events.slice(0,3);el('demoAlerts').textContent=events.join('\n')}
function stockEvent(r,old){const now=state(r);if(now===old)return;
 if(now===2)notify('نفد مخزون '+r[1]+' · الرف '+r[8]+'.');
 else if(now===1&&old!==2)notify('تنبيه للمالك · '+r[1]+'، المتبقي '+r[6]+'، حدّ الطلب '+r[7]+'، الرف '+r[8]+'.');
 else if(now===0)notify('عاد مخزون '+r[1]+' إلى مستوى أعلى من حدّ الطلب.');
 else notify('عادت الكمية، لكنها ما زالت منخفضة · '+r[1]+'.');
}
function change(r,amount){
 if(!products.includes(r)||r[6]+amount<0||r[6]+amount>999999)return;
 const before=state(r);r[6]+=amount;stockEvent(r,before);inventory();
}
function inventory(){
 const area=el('stock'),pos=area.scrollTop;area.replaceChildren();
 el('summary').textContent=products.length+' منتجات · منخفض '+products.filter(r=>state(r)===1).length+' · نفد '+products.filter(r=>state(r)===2).length;
 for(const r of products){const bar=node('div',undefined,'stockbar'),desc=node('div'),sell=node('button','بيع 1'),restock=node('button','إضافة 5');
 desc.append(node('b',r[1]),node('small','المتبقي '+r[6]+' · حدّ الطلب '+r[7]+' · '+['متوفر','منخفض','نفد'][state(r)],state(r)?'low':''));
 sell.disabled=!r[6];restock.disabled=r[6]>999994;sell.onclick=()=>change(r,-1);restock.onclick=()=>change(r,5);
 for(const b of [sell,restock])b.setAttribute('aria-label',b.textContent+' · '+r[1]);
 bar.append(desc,sell,restock);area.append(bar)}
 area.scrollTop=pos;
}
el('guard').onclick=()=>{notify('تنبيه تجريبي للمالك · حركة قرب المدخل بعد الإغلاق، يرجى التحقق.');face(9,'حركة بعد الإغلاق',['محاكاة حراسة','لا تحديد لهوية الأشخاص'])};
// Page 3, the base as the motion sensor feels it. Everything here is simulated.
const motions={
 rest:[2,'القاعدة مستقرة',['هاك مليح، راني واقف مستقيم!','أنا مستقرّ الآن.','Je suis bien stable.','I am stable now.']],
 pan:[3,'دوران الرأس فقط',['راني نشوف يمين ويسار، والقاعدة ثابتة.','أحرّك رأسي يميناً ويساراً فيما تبقى القاعدة ثابتة.','Ma tête tourne et ma base reste stable.','My head turns while my base stays still.']],
 turn:[8,'تعبير الدوار',['بالشوية عليّا، راني ندوخ!','على مهلك، أشعر بالدوار!','Doucement, j’ai la tête qui tourne !','Easy there, I feel dizzy!']],
 tilt:[7,'ميل القاعدة',['أوه، راني مايل شوية! رجّعني مستقيم من فضلك.','أشعر بأنني مائل. أعدني إلى وضع مستقيم، من فضلك.','Je penche ! Remettez-moi bien droit, s’il vous plaît.','I’m leaning! Please set me upright.']],
 tap:[10,'اهتزاز عابر',['حسّيت بنقزة صغيرة وعدّات.','شعرت باهتزاز عابر وانتهى.','J’ai senti une petite secousse. Elle est passée.','I felt a brief bump. It passed.']],
 shake:[9,'اهتزاز مستمر · السبب غير معروف',['كاين اهتزاز مستمر في القاعدة. ما نعرفش السبب، من فضلك تأكّد.','رصدت اهتزازاً مستمراً في قاعدة الروبوت. السبب غير معروف. يرجى التحقق.','Vibrations persistantes à la base. Cause inconnue. Veuillez vérifier.','Persistent vibration at the base. Cause unknown. Please check.']]
};
function motion(k){
 mode=k;if(k!=='tilt')el('tilt').value='0';
 const a=Number(el('tilt').value);el('angle').textContent=a+'°';const [f,t,lines]=motions[k];
 face(f,t,['محاكاة','MPU-6050',a+'°'],k,a);
 el('mHeading').textContent=k==='shake'?'إشعار خاص للمالك · محاكاة':'البشير';el('motionText').classList.toggle('active',k==='shake');
 answer('motionText',L(lines));for(const key of ['Pan','Turn','Tap','Shake','Rest'])el('m'+key).setAttribute('aria-pressed',String(k===key.toLowerCase()))
}
el('tilt').oninput=e=>motion(Number(e.target.value)?'tilt':'rest');
for(const key of ['Pan','Turn','Tap','Shake','Rest'])el('m'+key).onclick=()=>motion(key.toLowerCase());
// Page 5, the three ways of feeding the robot.
function power(i){
 supply=i;['usb','ext','both'].forEach((name,k)=>el(name).setAttribute('aria-pressed',String(k===i)));
 el('powerText').textContent=[
 'غذِّ لوحة NanoKit عبر منفذ USB. ابدأ بتجربة خفيفة. يقدّر دليل اللوحة القدرة المتاحة على خرج 5V بنحو 1 واط من الحاسوب و3 واط من محوّل USB مناسب. تحقّق من تيار الذروة قبل تشغيل السيرفو والصوت معاً.',
 'وصّل مصدر 5 فولت مستمر ومنظّم بالموجب إلى الطرف 11 أو 32، والسالب إلى الطرف 12 أو 31. هذه أرقام أطراف اللوحة. خصّص للسيرفو ولمضخّم الصوت فرعين مناسبين من المصدر قبل اللوحة، بأرضي مشترك وبعد التحقق من توافق الجهد والتيار.',
 'وصّل 5V المنظّم إلى الطرف 11 أو 32 والأرضي إلى 12 أو 31. حسب دليل V2020 تعطي اللوحة الأولوية للمدخل الخارجي وتفصل طاقة USB تلقائياً، ويبقى كابل البيانات للبرمجة والمراقبة. لا تربط موجبي المصدرين يدوياً.'
 ][i];face(2,'مخطط توضيحي · لا توجد قراءة حية',i===0?['USB','NanoKit ESP32']:i===1?['5V IN · 11 / 32','GND · 12 / 31']:['5V IN','USB Data']);
}
['usb','ext','both'].forEach((name,i)=>{el(name).onclick=()=>power(i)});
// Reading a stock file in the browser, as untrusted data: values only, at most 200 products and 1 MB.
const requireOK=(valid,msg='الملف غير صالح. استعمل نموذجاً مطابقاً دون صيغ أو روابط.')=>{if(!valid)throw new Error(msg)};
function csv(src){
 src=src.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n');
 const first=src.split('\n')[0],sep=first.includes(';')?';':first.includes('\t')?'\t':',';
 let rows=[],row=[],buf='',quoted=false,after=false;
 for(let i=0;i<=src.length;i++){
  let ch=src[i]??'\n';
  if(quoted){if(ch==='"'){if(src[i+1]==='"'){i++;buf+='"'}else{quoted=false;after=true}}else buf+=ch;continue}
  if(ch===sep||ch==='\n'){
   row.push(buf.trim());buf='';after=false;requireOK(row.length<=fields.length);
   if(ch==='\n'){if(row.some(Boolean))rows.push(row);row=[];requireOK(rows.length<=201)}
  }else if(ch==='"'&&!buf&&!after){quoted=true}
  else {requireOK(ch!=='"'&&!after);buf+=ch}
 }
 requireOK(!quoted);return rows
}
function validate(rows){
 requireOK(rows.length>=2&&rows.length<=201,'يجب أن يحتوي الملف على صفّ العناوين ومنتج واحد إلى 200 منتج.');
 requireOK(rows[0].map(v=>v.trim().toLowerCase()).join('|')===fields.join('|'),'انسخ أعمدة النموذج التسعة بنفس ترتيبها.');
 const seen=new Set();
 return rows.slice(1).map((row,j)=>{
 const r=Array.from(row,x=>String(x??'').trim()),err='تحقّق من صفّ البيانات رقم '+(j+1)+' ومن عدم تكرار الرمز.';
 requireOK(r.length===9&&r.every(x=>x.length>0&&x.length<=80&&!/^[=+@-]|[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069<>]/u.test(x)),err);
 requireOK(/^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$/.test(r[0])&&!seen.has(r[0].toUpperCase()),err);seen.add(r[0].toUpperCase());
 requireOK(/^\d{1,8}([.,]\d{1,2})?$/.test(r[4])&&/^[A-Z]{3}$/.test(r[5])&&/^\d{1,6}$/.test(r[6])&&/^\d{1,6}$/.test(r[7]),err);
 r[4]=r[4].replace(',','.');r[6]=Number(r[6]);r[7]=Number(r[7]);return r
 })
}
/* Restricted, offline reader for a single values-only Excel worksheet. */
async function sheetRows(bytes){
 const view=new DataView(bytes),buf=new Uint8Array(bytes),u16=i=>view.getUint16(i,true),u32=i=>view.getUint32(i,true),decode=new TextDecoder('utf-8',{fatal:true});
 requireOK(buf.length<=1048576&&buf.length>22);
 let end=buf.length-22;
 while(end>=Math.max(0,buf.length-65557)&&u32(end)!==0x06054b50)end--;
 requireOK(end>=Math.max(0,buf.length-65557)&&end+22+u16(end+20)===buf.length&&u16(end+4)===0&&u16(end+6)===0);
 const files=new Map(),n=u16(end+10);let p=u32(end+16),total=0;
 requireOK(n>0&&n<=80&&u16(end+8)===n&&p+u32(end+12)===end);
 for(let i=0;i<n;i++){
  requireOK(p+46<=end&&u32(p)===0x02014b50&&(u16(p+8)&1)===0);
  const method=u16(p+10),packed=u32(p+20),raw=u32(p+24),len=u16(p+28),at=u32(p+42),name=decode.decode(buf.subarray(p+46,p+46+len));
  requireOK(!files.has(name)&&!name.includes('..')&&!/vba|macrosheet|activeX|externalLink|embedding|calcChain|\.bin$|connections\.xml/i.test(name)&&[0,8].includes(method));
  total+=raw;requireOK(total<=4194304&&raw<=2097152&&at+30<=buf.length);
  files.set(name,{method,packed,raw,at,crc:u32(p+16)});p+=46+len+u16(p+30)+u16(p+32)
 }
 requireOK(p===end&&files.has('xl/worksheets/sheet1.xml')&&[...files.keys()].filter(name=>/^xl\/worksheets\/sheet\d+\.xml$/i.test(name)).length===1,'استخدم ورقة واحدة مطابقة للنموذج أو احفظها كملف CSV.');
 async function xml(name){
  const {method,packed,raw,at,crc}=files.get(name),start=at+30+u16(at+26)+u16(at+28);
  requireOK(u32(at)===0x04034b50&&u16(at+8)===method&&start+packed<=buf.length&&decode.decode(buf.subarray(at+30,at+30+u16(at+26)))===name);
  let data=buf.subarray(start,start+packed);
  if(method===8){
   let dec;try{dec=new DecompressionStream('deflate-raw')}catch{throw new Error('هذا المتصفح لا يدعم قراءة XLSX محلياً. احفظ الورقة بصيغة CSV UTF-8.')}
   const reader=new Blob([data]).stream().pipeThrough(dec).getReader(),flat=new Uint8Array(raw);
   let offset=0;while(true){const {value,done}=await reader.read();if(done)break;if(offset+value.length>raw){await reader.cancel();throw new Error('حجم الورقة غير صالح.')}flat.set(value,offset);offset+=value.length}
   requireOK(offset===raw);data=flat
  }
  requireOK(data.length===raw);
  let check=-1;for(const b of data){check^=b;for(let j=0;j<8;j++)check=(check>>>1)^((check&1)?0xedb88320:0)}
  requireOK(((check^-1)>>>0)===crc);
  const t=decode.decode(data);requireOK(!/<!DOCTYPE|<!ENTITY|<\?xml-stylesheet/i.test(t));
  const doc=new DOMParser().parseFromString(t,'application/xml');
  requireOK(!doc.getElementsByTagName('parsererror').length);return doc
 }
 const tags=(x,k)=>Array.from(x.getElementsByTagNameNS('*',k));
 const strings=files.has('xl/sharedStrings.xml')?tags(await xml('xl/sharedStrings.xml'),'si').map(si=>tags(si,'t').map(t=>t.textContent).join('')):[];
 const doc=await xml('xl/worksheets/sheet1.xml');
 requireOK(!tags(doc,'f').length&&!tags(doc,'hyperlink').length&&!tags(doc,'mergeCell').length);
 let result=[];for(const row of tags(doc,'row')){
  const out=Array(9).fill(''),seen=new Set();
  for(const c of tags(row,'c')){
   const ref=c.getAttribute('r'),type=c.getAttribute('t')||'n',v=tags(c,'v')[0]?.textContent??'';
   requireOK(/^[A-I][1-9]\d*$/.test(ref)&&['s','n','str','inlineStr'].includes(type));
   const pos=ref.charCodeAt(0)-65;requireOK(!seen.has(pos));seen.add(pos);
   if(type==='s')requireOK(/^\d+$/.test(v)&&Number(v)<strings.length);
   out[pos]=type==='s'?strings[Number(v)]:type==='inlineStr'?tags(c,'t').map(x=>x.textContent).join(''):v;
  }
  if(out.some(Boolean))result.push(out);requireOK(result.length<=201)
 }return result;
}
// A file is checked first and replaces the demonstration list only after the visitor agreed.
function clearFile(){pending=null;generation++;el('upload').value='';el('confirmRow').hidden=true;el('statusFile').textContent=''}
function install(rows){
 products=rows.map(row=>row.slice());active=null;budget=false;el('query').value='';events=[];el('demoAlerts').textContent='';inventory();clearFile();
 const low=products.filter(r=>state(r)===1),empty=products.filter(r=>state(r)===2);
 if(low.length||empty.length)notify('ملخص المخزون · منخفض '+low.length+'، نفد '+empty.length+'. راجع الكميات في القائمة.');
}
el('restore').onclick=()=>{install(fixtures);go(3)};
el('upload').onchange=async e=>{
 const file=e.target.files[0];clearFile();if(!file)return;const token=generation;
 try{
  requireOK(file.size<=1048576&&/\.(csv|xlsx)$/i.test(file.name),'اختر CSV أو XLSX بحجم لا يتجاوز 1 ميغابايت.');
  const buffer=await file.arrayBuffer();
  const rows=validate(/\.csv$/i.test(file.name)?csv(new TextDecoder('utf-8',{fatal:true}).decode(buffer)):await sheetRows(buffer));
  if(generation!==token)return;pending=rows;
  el('statusFile').textContent='تم التحقق من '+rows.length+' منتجات. أول منتج هو '+rows[0][1]+'، كميته '+rows[0][6]+'. سيحل الملف محل القائمة التجريبية مؤقتاً.';
  el('confirmRow').hidden=false;
 }catch(err){if(token===generation)el('statusFile').textContent=/^[\u0600-\u06ff]/.test(err.message)?err.message:'تعذّرت قراءة الملف. جرّب نموذج CSV بترميز UTF-8. لم يتغيّر المخزون.'}
};
el('discard').onclick=clearFile;el('apply').onclick=()=>{if(!pending)return;install(pending);el('statusFile').textContent='تم تطبيق الملف لهذه الجلسة فقط.'};
el('sample').onclick=()=>{
 const blob=new Blob(['\uFEFF'+[fields,...fixtures].map(r=>r.join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
 const a=node('a');a.href=URL.createObjectURL(blob);a.download='Al_Bashir_Inventory.csv';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1500)
};
el('edit').onclick=()=>{el('sheet').returnValue='';el('sheet').showModal()};
el('sheet').addEventListener('close',()=>{if(el('sheet').returnValue!=='ok')return;const info=new FormData(el('team'));el('about').textContent=[['school','المؤسسة'],['students','الفريق'],['supervisor','التأطير'],['work','مساهمة الطلبة']].map(([k,l])=>info.get(k).trim()?l+' — '+info.get(k).trim():'').filter(Boolean).join('\n')});
document.addEventListener('keydown',e=>{if(tab!==0||el('sheet').open||['SELECT','INPUT','TEXTAREA'].includes(e.target.tagName)||e.altKey||e.ctrlKey||e.metaKey)return;if(e.key==='ArrowLeft'||e.key==='ArrowRight'){e.preventDefault();show(Math.max(0,Math.min(5,current+(e.key==='ArrowLeft'?1:-1))))}});

/* ============================================ Part 2: the live sections ============================================ */
// What this page knows about the outside. `gateway` is the last answer of the shop's computer, `robot` the last
// report of the board (directly, or passed on by the gateway). Both are null until something really answered.
const live={gateway:null,robot:null,seen:0,owner:null,ownerOf:'',busy:false,pending:null};
live.session=Array.from(crypto.getRandomValues(new Uint8Array(12)),b=>b.toString(16).padStart(2,'0')).join('');

// One request to the address this page came from. It never throws: no answer is {ok:false}.
async function api(path,options={}){
 const stop=new AbortController(),timer=setTimeout(()=>stop.abort(),options.wait||4000);
 try{
  const answer=await fetch(path,{cache:'no-store',signal:stop.signal,method:options.method,headers:options.headers,body:options.body});
  const data=(answer.headers.get('Content-Type')||'').includes('json')?await answer.json():null;
  return {ok:answer.ok,status:answer.status,data};
 }catch{return {ok:false,status:0,data:null}}
 finally{clearTimeout(timer)}
}
const post=(path,body,headers={})=>api(path,{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(body)});
const ownerHeader=()=>({'X-Owner-Token':live.owner||''});
const source=()=>live.gateway?'gateway':live.robot?'device':'';

// Asks who serves this page. A file opened from a disk has nobody to ask.
async function refresh(){
 if(location.protocol==='file:'||document.hidden)return;
 const {ok,data}=await api('api/state',{wait:2500});
 if(ok&&data&&data.source==='device'){live.robot=data;live.gateway=null;live.seen=Date.now()}
 else if(ok&&data&&data.source==='gateway'){live.gateway=data;live.robot=data.robot&&data.robot.source==='device'?data.robot:null;live.seen=Date.now()}
 else if(Date.now()-live.seen>6000){live.gateway=null;live.robot=null}
 if(tab===5)talkHead();
 if(tab===6)deviceView();
 modeLabel();
}
let ticks=0;setInterval(()=>{ticks++;if(tab===6||ticks%3===0)refresh()},1500);

// The label in the header always says what kind of content is on screen.
function modeLabel(){
 let mode='demo',text='عرض تجريبي · بيانات تجريبية';
 if(tab===5){if(live.gateway){mode='live';text='حاسوب المتجر · قائمة المتجر'}else text='عرض تجريبي · عبارات مراجَعة'}
 if(tab===6){if(live.robot){mode='live';text='مباشر · ما أرسلته اللوحة'}else{mode='off';text='لا يوجد اتصال باللوحة'}}
 el('modeLabel').dataset.mode=mode;el('modeLabel').textContent=text;
}

/* ---- "اسأل البشير" -------------------------------------------------------------------------------------------- */
// Said when the shop's computer does not answer. Written for this delivery (resources/pending_review/phrases.json).
const offlineLines=['ما نقدرش نوصل لقائمة المحل دروك. اسأل البائع من فضلك.','لا أستطيع الوصول إلى قائمة المتجر الآن. اسأل البائع من فضلك.','Je ne peux pas consulter la liste du magasin pour le moment. Demandez au vendeur, s’il vous plaît.','I cannot reach the shop’s list right now. Please ask the staff.'];
function talkHead(){
 const on=Boolean(live.gateway);
 el('talkSource').textContent=on?'حاسوب المتجر':'عرض تجريبي';
 el('talkBrief').textContent=on?'يجيب البشير من قائمة المتجر المحفوظة على حاسوب المتجر. الأسعار والرفوف منسوخة من القائمة كما هي.':'حاسوب المتجر غير متصل بهذه الصفحة. يجيب البشير هنا من العبارات المراجَعة ومن قائمة العرض التجريبية فقط.';
 const ready=voiceReady();el('holdToTalk').disabled=!ready;
 el('voiceNote').textContent=ready?'يُرسل التسجيل إلى خدمة الصوت التي اختارها المالك.':live.robot&&live.robot.privacy&&live.robot.privacy.micMuted?'ميكروفون الروبوت مكتوم بالمفتاح. اكتب سؤالك.':'الصوت غير مفعّل. اكتب سؤالك.';
 const call=el('staffCall');if(call)call.hidden=source()!=='device';
}
function talk(){
 const chips=el('askChips');chips.replaceChildren();
 for(const [question] of questions[lang]){const b=node('button',question);b.dir=lang<2?'rtl':'ltr';b.lang=langs[lang];b.onclick=()=>ask(question);chips.append(b)}
 const call=node('button','نادِ البائع');call.id='staffCall';call.hidden=true;
 call.onclick=async()=>{const {ok}=await api('api/help',{method:'POST'});say('said',ok?'أُرسل طلب المساعدة إلى الروبوت.':'تعذّر إرسال الطلب.',true)};
 chips.append(call);talkHead();
 face(2,'البشير · سؤال مكتوب',[live.gateway?'حاسوب المتجر':'عرض تجريبي','من دون ميكروفون']);
}
// One line of the written conversation. The text is put in as text, never as markup.
function say(kind,text,arabic){
 const p=node('p',text,kind);p.dir=arabic?'rtl':kind==='asked'?'auto':lang<2?'rtl':'ltr';if(kind==='said'&&!arabic)p.lang=langs[lang];
 const log=el('askLog');log.append(p);while(log.children.length>8)log.firstChild.remove();log.scrollTop=log.scrollHeight;
}
// Without the shop's computer: a reviewed question gets its reviewed answer, a product name the demonstration's answer.
function demoAnswer(text){
 const asked=clean(text),known=questions[lang].find(([q])=>clean(q)===asked);
 if(known)return known[1];
 const before=el('query').value;let reply='';
 for(const attempt of [text,...text.split(/\s+/).filter(w=>w.length>2)]){el('query').value=attempt;active=null;budget=false;shop();reply=el('answer').textContent;if(active)break}
 el('query').value=before;active=null;return reply;
}
async function ask(text){
 text=String(text||'').trim().slice(0,200);if(!text||live.busy)return;
 live.busy=true;el('askText').value='';say('asked',text);
 face(1,'البشير يفكّر',[live.gateway?'حاسوب المتجر':'عرض تجريبي']);
 let reply;
 if(live.gateway){const {ok,data}=await post('api/ask',{text,lang:langs[lang],session:live.session});reply=ok&&data&&typeof data.reply==='string'?data.reply:L(offlineLines)}
 else reply=demoAnswer(text);
 say('said',reply);face(4,'البشير يجيب',[live.gateway?'حاسوب المتجر':'عرض تجريبي']);live.busy=false;
}
el('askForm').onsubmit=e=>{e.preventDefault();ask(el('askText').value)};
// The shop's computer forgets this customer's last question when the page is left.
addEventListener('pagehide',()=>{if(live.gateway&&navigator.sendBeacon)navigator.sendBeacon('api/session/end',new Blob([JSON.stringify({session:live.session})],{type:'application/json'}))});

// Optional voice, only when the owner configured it on the shop's computer and only while the button is held.
// The microphone of the computer is opened for one recording and closed again; nothing is kept in the page.
const voice={recorder:null,chunks:[],timer:null};
function voiceReady(){return Boolean(live.gateway&&live.gateway.voice&&live.gateway.voice.enabled&&window.isSecureContext&&navigator.mediaDevices&&window.MediaRecorder)}
async function voiceStart(){
 if(!voiceReady()||voice.recorder||live.busy)return;
 let stream;try{stream=await navigator.mediaDevices.getUserMedia({audio:true})}catch{el('voiceNote').textContent='لم يُسمح باستعمال الميكروفون.';return}
 voice.chunks=[];voice.recorder=new MediaRecorder(stream);
 voice.recorder.ondataavailable=e=>{if(e.data.size)voice.chunks.push(e.data)};
 voice.recorder.onstop=async()=>{
  stream.getTracks().forEach(t=>t.stop());clearTimeout(voice.timer);
  const blob=new Blob(voice.chunks,{type:voice.recorder.mimeType||'audio/webm'});voice.recorder=null;voice.chunks=[];
  el('holdToTalk').setAttribute('aria-pressed','false');el('voiceNote').textContent='';
  if(blob.size<800||blob.size>1000000)return;
  const bytes=new Uint8Array(await blob.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
  live.busy=true;face(1,'البشير يفكّر',['حاسوب المتجر']);
  const {ok,data}=await post('api/voice',{audio_base64:btoa(binary),mime:blob.type,lang:langs[lang],session:live.session},{});
  live.busy=false;
  if(!ok||!data||typeof data.reply!=='string'){say('said',L(offlineLines));return}
  if(data.heard)say('asked',String(data.heard).slice(0,200));
  say('said',data.reply);face(4,'البشير يجيب',['حاسوب المتجر']);
  if(data.audio_base64){const sound=Uint8Array.from(atob(data.audio_base64),c=>c.charCodeAt(0)),link=URL.createObjectURL(new Blob([sound],{type:data.audio_mime||'audio/mpeg'})),player=new Audio(link);player.onended=()=>URL.revokeObjectURL(link);player.play().catch(()=>URL.revokeObjectURL(link))}
 };
 voice.recorder.start();el('holdToTalk').setAttribute('aria-pressed','true');el('voiceNote').textContent='يسجّل الآن · ارفع إصبعك للإرسال';
 voice.timer=setTimeout(voiceStop,12000);
}
function voiceStop(){if(voice.recorder&&voice.recorder.state==='recording')voice.recorder.stop()}
el('holdToTalk').addEventListener('pointerdown',voiceStart);
for(const name of ['pointerup','pointerleave','pointercancel'])el('holdToTalk').addEventListener(name,voiceStop);
el('holdToTalk').addEventListener('keydown',e=>{if((e.key===' '||e.key==='Enter')&&!e.repeat){e.preventDefault();voiceStart()}});
el('holdToTalk').addEventListener('keyup',e=>{if(e.key===' '||e.key==='Enter')voiceStop()});

/* ---- "الجهاز" -------------------------------------------------------------------------------------------------- */
// The board's own words for its state, and the Arabic shown for each.
const STATES={boot:'يبدأ التشغيل','owner-setup':'ينتظر إعداد المالك',idle:'جاهز',scan:'ينظر حوله',approach:'شخص يقترب',greet:'يرحّب',listening:'يستمع',thinking:'يفكّر',speaking:'يجيب',waiting:'ينتظر سؤالاً',offline:'حاسوب المتجر لا يجيب',muted:'الميكروفون مكتوم','after-hours':'بعد الإغلاق',fault:'عطل'};
const MOTIONS={unavailable:'حسّاس الحركة غير متاح',uncalibrated:'لم يُعايَر بعد',rest:'القاعدة مستقرة',knock:'اهتزاز عابر',shaking:'اهتزاز مستمر · السبب غير معروف',tilt:'القاعدة مائلة','severe-tilt':'ميل شديد',rotation:'القاعدة تُدار',recovery:'عادت إلى الاستقرار'};
const CLIMATE={ok:'عادي',warm:'دافئ منذ مدة','sensor-fault':'الحسّاس لا يجيب',unknown:'لا قراءة بعد'};
const FACES={happy:0,curious:3,attentive:2,thinking:1,talking:4,sleepy:10,concerned:7,hot:9,dizzy:8,'playful-frown':7,'mic-muted':10,fault:9};
const seconds=ms=>ms<1500?'الآن':'قبل '+Math.round(ms/1000)+' ث';
const bound=(value,limit)=>Math.max(-limit,Math.min(limit,Number(value)||0));
function reading(title,value,small,warn){const d=node('div',undefined,warn?'warn':'');d.append(node('b',title),node('span',value));if(small)d.append(node('small',small));return d}
function device(){deviceView();refresh()}
function deviceView(){
 const r=live.robot,box=el('readings');
 el('deviceSource').textContent=r?'مباشر':'غير متصل';
 el('deviceBrief').textContent=r?'هذه القراءات أرسلتها اللوحة قبل لحظات.':live.gateway?'هذه الصفحة من حاسوب المتجر. لم يُضبط فيه عنوان الروبوت، أو أن الروبوت لا يجيب.':'افتح هذه الصفحة من شبكة الروبوت لترى قراءاته. الصفحات الأخرى تعمل من دونه.';
 box.replaceChildren();el('imuView').hidden=!r;
 if(!r){face(2,'لا توجد قراءة حية',['غير متصل']);ownerView();return}
 const pan=r.pan||{},range=r.range||{},air=r.climate||{},imu=r.imu||{},privacy=r.privacy||{},net=r.network||{},shopState=r.store||{};
 box.append(
  reading('الحالة',STATES[r.state]||String(r.state),'تحيات منذ التشغيل: '+(Number(r.greetings)||0)),
  reading('الرأس',(Number(pan.commandedDeg)||0)+'°',pan.inhibited?'الحركة موقوفة: القاعدة مائلة أو أوقفها المالك':pan.driven?'زاوية مطلوبة · لا يوجد قياس للزاوية الفعلية':'الحركة غير مفعّلة · الزاوية محسوبة فقط',!pan.driven||pan.inhibited),
  reading('المسافة أمام الرأس',range.known?range.cm+' سم':'غير معروفة',range.sceneCalibrated?seconds(Number(range.ageMs)||0):'لم يتعلّم المشهد الفارغ بعد: لا ترحيب',!range.sceneCalibrated),
  reading('أمام الروبوت',range.present?'شخص قريب':'لا أحد','الحسّاس يقيس مسافة فقط، ولا يتعرّف على أحد'),
  reading('هواء المكان',air.status==='ok'||air.status==='warm'?air.tempC+'° · '+air.humidity+'%':CLIMATE[air.status]||'لا قراءة',(CLIMATE[air.status]||'')+' · '+seconds(Number(air.ageMs)||0)+' · ليس كاشف حريق',air.status==='warm'||air.status==='sensor-fault'),
  reading('الميكروفون',privacy.micMuted?'مكتوم بالمفتاح':privacy.capturing?'يعمل الآن':'متوقف',privacy.audioBuilt?'يعمل أثناء الضغط على زر التحدّث فقط':'الصوت غير مفعّل في هذا البرنامج',privacy.micMuted),
  reading('الشبكة',net.mode==='shop-wifi'?'شبكة المتجر':'شبكة الروبوت الخاصة',net.gateway?'حاسوب المتجر يجيب':'حاسوب المتجر لا يجيب'),
  reading('المتجر',shopState.afterHours?'مغلق':shopState.setupDone?'مفتوح':'إعداد المالك لم يكتمل',(shopState.quiet?'وضع هادئ · ':'')+(shopState.staffCalled?'طُلب البائع':''),!shopState.setupDone)
 );
 const view=el('imuView');view.dataset.class=String(imu.class);
 el('imuPlate').style.setProperty('--roll',bound(imu.rollDeg,30)+'deg');el('imuPlate').style.setProperty('--pitch',bound(imu.pitchDeg,20)+'px');
 el('imuClass').textContent=MOTIONS[imu.class]||String(imu.class);
 el('imuNumbers').textContent='الميل '+(Number(imu.tiltDeg)||0)+'° · الدوران '+(Number(imu.rateDps)||0)+'°/ث · الاهتزاز '+(Number(imu.vibrationRmsG)||0)+' g · '+seconds(Number(imu.ageMs)||0);
 el('imuNote').textContent=imu.selfInduced?'أثناء حركة الروبوت نفسه أو كلامه':!imu.calibrated?'لم يعاير المالك الحسّاس بعد':imu.needsOwnerAck?'ينتظر تأكيد المالك بعد ميل شديد':'الحسّاس في القاعدة: يسجّل حركتها ولا يحدّد سببها';
 face(FACES[r.face]??2,STATES[r.state]||'',['مباشر',MOTIONS[imu.class]||''].filter(Boolean),'',bound(imu.rollDeg,24));
 ownerView();
}

/* ---- the owner ------------------------------------------------------------------------------------------------ */
// On the robot the owner signs in with the pairing code, on the shop's computer with the password. Either stays
// in this page's memory until the page is closed or "خروج" is pressed.
const ACTIONS=[['calibrate-imu','معايرة حسّاس الحركة'],['calibrate-scene','تعلّم المشهد الفارغ'],['center','توسيط الرأس'],['motion-off','إيقاف الحركة'],['motion-on','السماح بالحركة'],['ack-tilt','تأكيد بعد ميل شديد'],['quiet-on','وضع هادئ'],['quiet-off','إلغاء الوضع الهادئ'],['after-hours-on','إغلاق المحل'],['after-hours-off','فتح المحل'],['setup-done','إنهاء الإعداد']];
const FILE_ERRORS={'bad-cell':'خانة فارغة أو فيها صيغة أو رمز غير مسموح','bad-sku':'رمز منتج غير صالح أو مكرّر','bad-number':'سعر أو عملة أو كمية غير صالحة','header':'انسخ أعمدة النموذج التسعة بنفس ترتيبها','row-count':'يجب أن يحتوي الملف على منتج واحد إلى 200 منتج','too-many-rows':'أكثر من 200 منتج','too-large':'الملف أكبر من 1 ميغابايت','file-type':'اختر ملف CSV أو XLSX','not-utf8':'احفظ ملف CSV بترميز UTF-8','one-sheet-only':'استخدم ورقة واحدة فقط','not-plain-values':'الملف فيه صيغ أو روابط أو ماكرو','preview-expired':'انتهت مهلة المعاينة. اختر الملف من جديد'};
function ownerSignOut(note){live.owner=null;live.ownerOf='';live.pending=null;if(note!==undefined)el('ownerNote').textContent=note;ownerView()}
function ownerView(){
 const kind=source();if(live.owner&&live.ownerOf!==kind){live.owner=null;live.ownerOf=''}
 const signed=Boolean(live.owner);
 el('ownerForm').hidden=signed||!kind;el('ownerOut').hidden=!signed;
 el('ownerSecret').placeholder=kind==='device'?'رمز الاقتران':'كلمة سرّ المالك';
 el('ownerRobot').hidden=!(signed&&kind==='device');el('ownerStore').hidden=!(signed&&kind==='gateway');
 if(!kind)el('ownerNote').textContent='يظهر دخول المالك عند فتح الصفحة من الروبوت أو من حاسوب المتجر.';
 else if(!signed&&!el('ownerNote').textContent)el('ownerNote').textContent=kind==='device'?'رمز الاقتران طُبع مرة واحدة على منفذ USB عند أول تشغيل للروبوت.':'صفحات المالك تعمل على حاسوب المتجر نفسه فقط.';
}
el('ownerForm').onsubmit=async e=>{
 e.preventDefault();const secret=el('ownerSecret').value,kind=source();el('ownerSecret').value='';if(!secret||!kind)return;
 const answer=kind==='device'?await api('api/owner/login',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:'code='+encodeURIComponent(secret)}):await post('api/owner/login',{password:secret});
 if(answer.ok&&answer.data&&answer.data.token){live.owner=String(answer.data.token);live.ownerOf=kind;el('ownerNote').textContent='';ownerView();if(kind==='gateway')realStock()}
 else el('ownerNote').textContent=answer.status===429?'محاولات كثيرة. انتظر دقيقة ثم حاول.':answer.data&&answer.data.error==='owner-pages-on-the-shop-computer-only'?'صفحات المالك تعمل على حاسوب المتجر نفسه فقط.':answer.status===403?'الرمز غير صحيح.':'تعذّر الدخول.';
};
el('ownerOut').onclick=async()=>{if(live.ownerOf==='gateway')await post('api/owner/logout',{},ownerHeader());else await api('api/owner/action',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded',...ownerHeader()},body:'do=logout'});ownerSignOut('تم الخروج.')};
// A named action for the robot. The page can only pick a name from this list; it cannot send an angle or a pin.
for(const [name,label] of ACTIONS){const b=node('button',label);b.onclick=async()=>{
 const answer=await api('api/owner/action',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded',...ownerHeader()},body:'do='+name});
 if(answer.status===401){ownerSignOut('انتهت الجلسة. ادخل من جديد.');return}
 el('ownerNote').textContent=answer.ok?'أُرسل الطلب إلى اللوحة: '+label+'. راقب القراءات لترى ما تغيّر.':'رفضت اللوحة الطلب.';refresh()};el('ownerActions').append(b)}

// The real list of the shop, for the signed-in owner on the shop's computer.
async function realStock(){
 const [stock,notices]=await Promise.all([api('api/owner/stock',{headers:ownerHeader()}),api('api/owner/alerts',{headers:ownerHeader()})]);
 if(stock.status===401||notices.status===401){ownerSignOut('انتهت الجلسة. ادخل من جديد.');return}
 if(!stock.ok||!stock.data)return;
 const rows=stock.data.rows||[],area=el('realStock'),pos=area.scrollTop;area.replaceChildren();
 el('realSummary').textContent=rows.length+' منتجات · منخفض '+rows.filter(r=>r.state==='low').length+' · نفد '+rows.filter(r=>r.state==='empty').length;
 for(const r of rows){const bar=node('div',undefined,'stockbar'),desc=node('div'),sell=node('button','بيع 1'),restock=node('button','إضافة 5');
  desc.append(node('b',r.name_ar),node('small','المتبقي '+r.qty+' · حدّ الطلب '+r.reorder_at+' · '+({ok:'متوفر',low:'منخفض',empty:'نفد'})[r.state],r.state==='ok'?'':'low'));
  sell.disabled=!r.qty;sell.onclick=()=>adjust(r.sku,-1);restock.onclick=()=>adjust(r.sku,5);
  for(const b of [sell,restock])b.setAttribute('aria-label',b.textContent+' · '+r.name_ar);
  bar.append(desc,sell,restock);area.append(bar)}
 area.scrollTop=pos;
 const open=((notices.data&&notices.data.alerts)||[]).filter(a=>!a.acknowledged).slice(0,3);
 el('realAlerts').textContent=open.map(a=>a.message).join('\n');el('ackAlerts').disabled=!open.length;
}
async function adjust(sku,delta){const answer=await post('api/owner/stock/adjust',{sku,delta},ownerHeader());if(answer.status===401){ownerSignOut('انتهت الجلسة. ادخل من جديد.');return}realStock()}
el('ackAlerts').onclick=async()=>{await post('api/owner/alerts/ack',{},ownerHeader());realStock()};
el('undoImport').onclick=async()=>{const {data}=await post('api/owner/import/rollback',{},ownerHeader());el('realFile').textContent=data&&data.restored?'عادت القائمة السابقة.':'لا توجد قائمة سابقة للرجوع إليها.';realStock()};
function realClear(){live.pending=null;el('realUpload').value='';el('realConfirm').hidden=true}
el('realUpload').onchange=async e=>{
 const file=e.target.files[0];realClear();el('realFile').textContent='';if(!file)return;
 if(file.size>1048576||!/\.(csv|xlsx)$/i.test(file.name)){el('realFile').textContent='اختر CSV أو XLSX بحجم لا يتجاوز 1 ميغابايت.';return}
 const bytes=new Uint8Array(await file.arrayBuffer());let binary='';for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
 const {ok,status,data}=await post('api/owner/import/preview',{filename:file.name,data_base64:btoa(binary)},ownerHeader());
 if(status===401){ownerSignOut('انتهت الجلسة. ادخل من جديد.');return}
 if(!ok||!data){el('realFile').textContent='لم يُقبل الملف: '+(FILE_ERRORS[data&&data.code]||'تعذّرت قراءته')+(data&&data.row?' · صفّ البيانات رقم '+data.row:'')+'. لم يتغيّر شيء.';return}
 if(data.identical){el('realFile').textContent='هذا الملف هو القائمة الحالية نفسها. لا شيء للتغيير.';return}
 live.pending=data.import_id;el('realConfirm').hidden=false;
 el('realFile').textContent='تم التحقق من '+data.products+' منتجات: '+data.added.length+' جديد، '+data.changed.length+' معدّل، '+data.removed.length+' محذوف. سيحل الملف محل قائمة المتجر، ويمكن التراجع خطوة واحدة.';
};
el('realDiscard').onclick=async()=>{if(live.pending)await post('api/owner/import/discard',{import_id:live.pending},ownerHeader());realClear();el('realFile').textContent=''};
el('realApply').onclick=async()=>{
 if(!live.pending)return;const {ok,data}=await post('api/owner/import/commit',{import_id:live.pending},ownerHeader());realClear();
 el('realFile').textContent=ok?'تم تحديث قائمة المتجر.':'لم تُحدَّث القائمة: '+(FILE_ERRORS[data&&data.code]||'خطأ')+'.';realStock()};

// Start: the first page of the demonstration, and one question about who serves this page.
go(0);refresh();

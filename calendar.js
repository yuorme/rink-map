// Only indoor rinks with published public skating sessions participate.
;(() => {
 const colours={East:'#1467c4',West:'#8050be',South:'#047960',Central:'#ba510c',North:'#b12b68'}
 const venues=data.filter(r=>r[3]==='Indoor' && r[8]?.slots?.length)
   .sort((a,b)=>a[0].localeCompare(b[0]))
 if(!venues.length)return
 const regionOf=r=>Object.hasOwn(colours,r[8].region)?r[8].region:'Other'
 const regions=[...Object.keys(colours),'Other'].filter(name=>venues.some(r=>regionOf(r)===name))
 const sessions=venues.flatMap(r=>r[8].slots.map(([start,end],i)=>{
  const [day,hours]=r[8].calendar[i]
  return {r,region:regionOf(r),day,hours,start,end}
 })).sort((a,b)=>a.start-b.start||a.r[0].localeCompare(b.r[0]))
 const dayKey=d=>new Date(d).toISOString().slice(0,10)
 const today=()=>dayKey(Date.now()+settings.timeOffset)
 const format=(date,options)=>new Date(date).toLocaleDateString('en-CA',{...options,timeZone:'UTC'})
 const fullDate=day=>format(day,{month:'long',weekday:'long',day:'numeric',year:'numeric'})
 const colour=region=>colours[region]||'#55687b'
 const cal=$('#calendar'),days=$('#calDays'),agenda=$('#calEvents'),rink=$('#calRink')
 const locate=$('#calLocate')
 const distanceFields=new Map()
 locate.onclick=()=>watch===null?startLocation():disableLocation()
 window.addEventListener('rinklocation',({detail})=>{
  locate.textContent=stopButton.hidden?'Use my location':'Stop location'
  const status=$('#calLocationStatus')
  if(status.textContent!==detail)status.textContent=detail
  for(const [field,r] of distanceFields)field.innerHTML=distanceLabel(r)
 })
 const all='All regions'
 let region=all, previousToday=today(), selectedDay=previousToday, events=sessions
 function matching(){
  return sessions.filter(e=>(region===all||region===e.region)&&
     (rink.value===''||e.r===venues[Number(rink.value)]))
 }
 function refreshRinks(){
  rink.replaceChildren(new Option('All rinks',''))
  venues.forEach((r,i)=>{
   if(region===all||region===regionOf(r))rink.add(new Option(r[0],String(i)))
  })
 }
 function applyFilter(){
  events=matching()
  if(!events.some(e=>e.day===selectedDay)){
   const monthEvents=events.filter(e=>e.day.startsWith(selectedDay.slice(0,7)))
   selectedDay=(monthEvents.find(e=>e.day>selectedDay)||monthEvents.at(-1))?.day||selectedDay
  }
  renderCalendar()
 }
 for(const name of [all,...regions]){
  const b=document.createElement('button')
  b.textContent=name
  if(name!==all)b.style.setProperty('--region',colour(name))
  b.setAttribute('aria-pressed',name===all)
  b.onclick=()=>{
   region=region===name?all:name
   for(const item of $('#calRegions').children)item.setAttribute('aria-pressed',item.textContent===region)
   refreshRinks()
   applyFilter()
  }
  $('#calRegions').append(b)
 }
 refreshRinks()
 rink.onchange=applyFilter
 $('#calTimezone').textContent=(settings.timezone.split('/').pop().replaceAll('_',' '))+' time'
 function renderCalendar(focusDay=false){
  const [year,month]=selectedDay.split('-').map(Number)
  const firstDay=Date.UTC(year,month-1,1), leading=new Date(firstDay).getUTCDay()
  const last=new Date(Date.UTC(year,month,0)).getUTCDate()
  const calendarToday=today()
  $('#calMonthTitle').textContent=format(firstDay,{year:'numeric',month:'long'})
  const cells=document.createDocumentFragment()
  const byDay=new Map()
  for(const e of events){
   if(!byDay.has(e.day))byDay.set(e.day,[])
   byDay.get(e.day).push(e)
  }
  for(let i=0;i<leading;i++)cells.append(document.createElement('span'))
  for(let n=1;n<=last;n++){
   const key=dayKey(Date.UTC(year,month-1,n))
   const matches=byDay.get(key)||[]
   const activeRegions=regions.filter(region=>matches.some(e=>e.region===region))
   const b=document.createElement('button')
   const label=matches.length+' '+(matches.length===1?'session':'sessions')
   b.setAttribute('aria-label',[fullDate(key),label,...activeRegions].join(', '))
   b.setAttribute('aria-pressed',key===selectedDay)
   if(key===calendarToday)b.setAttribute('aria-current','date')
   b.className=matches.length?'hasSkates':''
   b.innerHTML='<span class="dayNum">'+n+'</span>'
   if(matches.length){
    const count=document.createElement('span')
    count.className='sessionCount'
    count.innerHTML=matches.length+'<span> '+(matches.length===1?'session':'sessions')+'</span>'
    const dots=document.createElement('span')
    dots.className='calDots'
    for(const name of activeRegions){
     const dot=document.createElement('i')
     dot.style.backgroundColor=colour(name)
     dots.append(dot)
    }
    b.append(count,dots)
   }
   b.onclick=()=>{selectedDay=key;renderCalendar(true)}
   cells.append(b)
  }
  days.replaceChildren(cells)
  if(focusDay)days.querySelector('[aria-pressed=true]').focus({preventScroll:true})
  $('#calDate').textContent=fullDate(selectedDay)
  distanceFields.clear()
  agenda.replaceChildren()
  for(const event of byDay.get(selectedDay)||[]){
   const {r,hours,region,start,end}=event
   const card=document.createElement('article')
   card.style.setProperty('--region',colour(region))
   card.innerHTML='<div class="calLine"><strong>'+esc(hours)+'</strong><span class="calState"></span></div>'+
     '<h3>'+esc(r[0])+'</h3><div class="calPlace"><span class="distance">'+distanceLabel(r)+'</span><strong>'+esc(region)+'</strong> · '+esc(r[1])+'</div>'+
     (r[6]?'<p>'+esc(r[6])+'</p>':'')+'<div class="calLinks"></div>'
   distanceFields.set(card.querySelector('.distance'),r)
   card.dataset.start=start
   card.dataset.end=end
   for(const [title,url] of [['Venue schedule',r[8].source],['Google Maps',r[7]]]){
    if(!url?.startsWith('https://'))continue
    const link=document.createElement('a')
    link.href=url
    link.target='_blank'
    link.rel='noopener'
    link.textContent=title+' →'
    card.querySelector('.calLinks').append(link)
   }
   agenda.append(card)
  }
  if(!agenda.children.length){
   const msg=document.createElement('p')
   msg.className='calNone'
   msg.textContent='No public skates listed for this day.'
   agenda.append(msg)
   const adjacent=[['Next',events.find(e=>e.day>selectedDay)],
                   ['Previous',events.filter(e=>e.day<selectedDay).at(-1)]]
   for(const [direction,entry] of adjacent){
    if(!entry)continue
    const jump=document.createElement('button')
    jump.textContent=direction+' listed day · '+format(entry.day,{month:'short',day:'numeric',year:'numeric'})
    jump.onclick=()=>{selectedDay=entry.day;renderCalendar(true)}
    agenda.append(jump)
   }
  }
  agenda.scrollTop=0
  refreshStates()
  if(focusDay&&matchMedia('(max-width:720px)').matches){
   const bounds=cal.getBoundingClientRect()
   const needed=agenda.firstElementChild.getBoundingClientRect().bottom+12-bounds.bottom
   const limit=$('#calDate').getBoundingClientRect().top-bounds.top-70
   cal.scrollTop+=Math.max(0,Math.min(needed,limit))
  }
 }
 function refreshStates(){
  const now=Date.now()
  for(const el of agenda.querySelectorAll('article')){
   const state=now>=Number(el.dataset.end)?'Ended':now>=Number(el.dataset.start)?'In progress':'Upcoming'
   const badge=el.querySelector('.calState')
   if(badge.textContent!==state)badge.textContent=state
   badge.classList.toggle('live',state==='In progress')
  }
 }
 function moveMonth(delta){
  const [year,month]=selectedDay.split('-').map(Number)
  const target=dayKey(Date.UTC(year,month-1+delta,1))
  selectedDay=events.find(e=>e.day.startsWith(target.slice(0,7)))?.day||target
  renderCalendar()
 }
 $('#calPrev').onclick=()=>moveMonth(-1)
 $('#calNext').onclick=()=>moveMonth(1)
 $('#calToday').onclick=()=>{selectedDay=today();renderCalendar()}
 const strip=$('#skateBanner'), banner=$('#nextSkate'), slide=$('#skateSlide')
 const pause=$('#skatePause'), advance=$('#skateAdvance')
 const free=sessions.filter(e=>e.r[8].free===true)
 const zoneLabel=$('#calTimezone').textContent
 const reduced=matchMedia('(prefers-reduced-motion: reduce)')
 let bannerDay, options=[], index=0, paused=reduced.matches, timer
 function scheduleRotation(){
  clearTimeout(timer)
  if(options.length<2||paused||document.hidden)return
  timer=setTimeout(()=>{
   if(banner.matches(':focus-visible')||banner.matches(':hover')&&matchMedia('(hover:hover)').matches){
    scheduleRotation()
   }else rotate()
  },6000)
 }
 function setPaused(value){
  paused=value
  pause.setAttribute('aria-label',paused?'Play skate rotation':'Pause skate rotation')
  pause.title=pause.getAttribute('aria-label')
  pause.querySelector('path').setAttribute('d',paused?'M6 3v18l14-9z':'M5 4h5v16H5zM14 4h5v16h-5z')
  scheduleRotation()
 }
 function rotate(){
  if(bannerDay!==today()||options.length<2){updateBanner();return}
  index=(index+1)%options.length
  drawBanner(true)
  scheduleRotation()
 }
 pause.onclick=()=>setPaused(!paused)
 advance.onclick=rotate
 reduced.addEventListener('change',()=>setPaused(reduced.matches))
 function updateBanner(){
  const day=today()
  if(day!==bannerDay){
   bannerDay=day
   options=free.filter(e=>e.day===day)
   if(!options.length){
    const future=free.find(e=>e.day>day)
    if(future)options=[future]
   }
   const first=options.findIndex(e=>e.end>Date.now())
   index=first<0?0:first
   pause.hidden=advance.hidden=options.length<2
   setPaused(paused)
   strip.hidden=false
   map.invalidateSize({pan:false})
  }
  drawBanner(false)
 }
 function drawBanner(animate){
  const e=options[index], now=Date.now()
  const isToday=e?.day===bannerDay
  const title=isToday?'Free indoor skate':'Next free indoor skate'
  const state=e&&(now>=e.end?'Ended':now>=e.start?'Now':'Today')
  const when=isToday?state:e?format(e.day,{weekday:'short',month:'short',day:'numeric'}):''
  const label=e?[when+' · '+e.hours+' '+zoneLabel,e.r[0],e.r[8].bannerNote]
   .filter(Boolean).join(' · '):'No upcoming sessions listed'
  const count=options.length>1?(index+1)+' of '+options.length+' · ':''
  const description=count+title+' · '+label
  if(banner.getAttribute('aria-label')===description)return
  const previous=animate&&!reduced.matches?slide.cloneNode(true):null
  banner.disabled=!e
  banner.setAttribute('aria-label',description)
  advance.querySelector('span').textContent=(index+1)+'/'+options.length
  slide.querySelector('.skateTitle').textContent=title
  slide.querySelector('.fullSkate').textContent=label
  const hours=e?.hours.replaceAll(':00','').replace(/ (am|pm)–(?=.* \1$)/,'–').replaceAll(' ','')
  slide.querySelector('.shortWhen').textContent=e?' · '+when+' '+hours:''
  const name=e?.r[0].replace('Community Centre','CC')
  const venue=e?.r[8].bannerNote?name.split(' · ').at(-1):name
  slide.querySelector('.shortRink').textContent=e?
   [venue,e.r[8].bannerNote].filter(Boolean).join(' · '):label
  if(previous){
   previous.removeAttribute('id')
   previous.setAttribute('aria-hidden','true')
   banner.querySelector('[aria-hidden=true]')?.remove()
   banner.append(previous)
   const timing={duration:360,easing:'ease-in-out'}
   previous.animate({transform:['translateY(0)','translateY(-100%)']},timing).onfinish=()=>previous.remove()
   slide.animate({transform:['translateY(100%)','translateY(0)']},timing)
  }
 }
 banner.onclick=()=>{
  const nextSkate=options[index]
  if(!nextSkate)return
  region=all
  for(const item of $('#calRegions').children)item.setAttribute('aria-pressed',item.textContent===all)
  refreshRinks()
  rink.value=String(venues.indexOf(nextSkate.r))
  selectedDay=nextSkate.day
  events=matching()
  if(cal.hidden)location.hash='calendar'
  showCalendar(true)
  const card=agenda.querySelector('[data-start="'+nextSkate.start+'"]')
  if(card){
   card.tabIndex=-1
   card.focus({preventScroll:true})
   card.scrollIntoView({block:'nearest'})
  }
 }
 updateBanner()
 function refreshCalendar(force=false){
  updateBanner()
  if(cal.hidden)return
  const current=today()
  if(current!==previousToday){
   if(selectedDay===previousToday)selectedDay=current
   previousToday=current
   force=true
  }
  if(force)renderCalendar()
  else refreshStates()
 }
 function showCalendar(open){
  $('#viewCalendar').setAttribute('aria-pressed',open)
  $('#viewMap').setAttribute('aria-pressed',!open)
  $('#mapView').inert=open
  cal.hidden=!open
  if(open)refreshCalendar(true)
  else map.invalidateSize()
 }
 $('#views').hidden=false
 $('#viewMap').onclick=()=>{if(!cal.hidden)location.hash='map'}
 $('#viewCalendar').onclick=()=>{if(cal.hidden)location.hash='calendar'}
 const syncView=()=>{
  const open=location.hash==='#calendar'
  if(open===cal.hidden)showCalendar(open)
 }
 window.addEventListener('hashchange',syncView)
 syncView()
 setInterval(()=>refreshCalendar(),15000)
 document.addEventListener('visibilitychange',()=>{refreshCalendar();scheduleRotation()})
})()

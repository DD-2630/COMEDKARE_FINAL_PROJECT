// Layered ridges drawn from a fixed seed so the illustration is stable offline.
export function landscape(){
  let seed=408
  const random=()=> (seed=seed*16807%2147483647)/2147483647
  function ridge(points,color,rough){
    let path=''
    for(let i=1;i<points.length;i++){
      const [x,y]=points[i-1],[u,v]=points[i]
      for(let j=x;j<u;j+=3)path+=j+','+Math.round(y+(j-x)/(u-x)*(v-y)+random()*rough)+' '
    }
    return '<polygon points="0,275 '+path+' 900,275" fill="'+color+'"/>'
  }
  const trees=(from,to,y,h,color)=>Array.from({length:Math.floor((to-from)/5)},(_,i)=>{
    const x=from+i*5, tall=h*(.15+random()**3)
    return '<use href="#fir" fill="'+color+'" transform="translate('+x+' '+(y(x)+3)+') scale('+(tall/100)+')"/>'
  }).join('')
  return `<svg class="land" viewBox="0 0 900 260" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">
    <defs>
      <linearGradient id="haze" x2="0" y2="1"><stop stop-color="#367465"/><stop offset=".68" stop-color="#aac1a1"/><stop offset="1" stop-color="#e8c389"/></linearGradient>
      <linearGradient id="fade"><stop stop-color="#123d34"/><stop offset=".22" stop-color="#123d34" stop-opacity=".95"/><stop offset=".65" stop-color="#123d34" stop-opacity="0"/></linearGradient>
      <path id="fir" d="M0-100L-9-66 -5-69 -15-45 -8-49 -19-23 -10-27 -25-3 -2-7 -2 1H2V-7L23-3 11-27 18-23 7-49 14-45 5-69 8-66Z"/>
      <filter id="grain"><feTurbulence type="fractalNoise" baseFrequency=".56" numOctaves="3" stitchTiles="stitch"/></filter>
    </defs>
    <rect width="900" height="260" fill="url(#haze)"/>
    <circle cx="652" cy="89" r="48" fill="#ffda89"/>
    <path d="M365 86l94-7 10 2 52-1 24 4 47 2zm190 14 49-3 25-4 22 3 55-1 44 5zM675 62l82-10 37 7 100 3z" fill="#f4e7bf" opacity=".35"/>
    ${ridge([[0,150],[340,125],[400,86],[427,94],[510,50],[545,82],[558,80],[596,114],[652,134],[709,100],[743,111],[800,55],[870,112],[900,90]],'#5f8a79',6)}
    <path fill="#dce0bc" opacity=".65" d="M438 90L510 51 547 85 521 72 538 95 507 70 490 94 494 72 472 90 480 75ZM760 98L800 56 845 94 804 75 819 98 795 75 790 86 785 79Z"/>
    ${ridge([[0,99],[270,132],[380,95],[480,153],[535,123],[553,125],[578,114],[620,146],[715,163],[861,86],[900,84]],'#427263',6)}
    ${ridge([[0,123],[306,169],[403,138],[449,153],[485,148],[534,171],[607,180],[698,145],[765,132],[833,94],[900,75]],'#2c5b50',6)}
    ${trees(550,910,x=>210-(x-550)*.32,27,'#244f45')}
    ${ridge([[0,100],[290,148],[418,176],[524,211],[650,177],[742,149],[900,98]],'#244f45',4)}
    ${trees(300,652,x=>127+(x-300)*.34,42,'#163e37')}
    ${ridge([[0,180],[305,126],[510,198],[667,244],[900,176]],'#163e37',4)}
    <g transform="translate(740 177)" stroke="#0c302d" stroke-width="3" fill="none">
    <path d="M-25 0L-15-66H15L25 0M-24-4L17-60M24-4L-17-60M-21-30H21M-28-77V-63H28V-77M-28-76H28"/>
    <path fill="#0e3530" d="M-18-68V-92H18V-68ZM-24-94L0-105 24-94ZM-29-65H29V-61H-29Z"/>
    <path stroke="#fada94" stroke-width="8" stroke-dasharray="7 4" d="M-14-85H15"/>
    <path stroke-width="1.7" d="M0-104V-136M0-135q8-4 19 3l-19 5" fill="#132f29"/></g>
    <path d="M530 59q6-3 11 3 1-6 9-7M565 42q5 0 9 4 3-6 8-5M579 65q3-1 7 3 4-5 8-4" fill="none" stroke="#173d34" stroke-width="1.7"/>
    ${trees(775,915,x=>185-(x-775)*.25,98,'#0c302d')}
    ${trees(576,708,x=>255-(x-576)*.62,39,'#0c302d')}
    ${ridge([[0,220],[550,264],[622,230],[702,173],[759,169],[810,180],[900,139]],'#0c302d',6)}
    <rect width="900" height="260" opacity=".08" filter="url(#grain)"/>
    <rect width="900" height="260" fill="url(#fade)"/></svg>`
}

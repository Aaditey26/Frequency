(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const a of document.querySelectorAll('link[rel="modulepreload"]'))o(a);new MutationObserver(a=>{for(const s of a)if(s.type==="childList")for(const n of s.addedNodes)n.tagName==="LINK"&&n.rel==="modulepreload"&&o(n)}).observe(document,{childList:!0,subtree:!0});function i(a){const s={};return a.integrity&&(s.integrity=a.integrity),a.referrerPolicy&&(s.referrerPolicy=a.referrerPolicy),a.crossOrigin==="use-credentials"?s.credentials="include":a.crossOrigin==="anonymous"?s.credentials="omit":s.credentials="same-origin",s}function o(a){if(a.ep)return;a.ep=!0;const s=i(a);fetch(a.href,s)}})();const G="";async function h(e,t={}){const i={"Content-Type":"application/json",...t.headers},o=localStorage.getItem("access_token");o&&(i.Authorization=`Bearer ${o}`);const a=await fetch(`${G}${e}`,{...t,headers:i,credentials:"include"});if(a.status===401){if(await we())return i.Authorization=`Bearer ${localStorage.getItem("access_token")}`,fetch(`${G}${e}`,{...t,headers:i,credentials:"include"});throw localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),window.location.href="/#welcome",new Error("Unauthorized")}if(!a.ok){const s=await a.json().catch(()=>({detail:"Request failed"}));throw new Error(s.detail||`HTTP ${a.status}`)}return a.status===204?null:a.json()}async function we(){const e=localStorage.getItem("refresh_token");if(!e)return!1;try{const t=await fetch(`${G}/auth/refresh`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:e})});if(!t.ok)return!1;const i=await t.json();return localStorage.setItem("access_token",i.access_token),!0}catch{return!1}}const y={auth:{signup:e=>h("/auth/signup",{method:"POST",body:JSON.stringify(e)}),login:e=>h("/auth/login",{method:"POST",body:JSON.stringify(e)}),me:()=>h("/auth/me"),logout:()=>h("/auth/logout",{method:"POST"}),deleteMe:()=>h("/auth/me",{method:"DELETE"})},profile:{get:()=>h("/profile"),create:e=>h("/profile",{method:"POST",body:JSON.stringify(e)}),update:e=>h("/profile",{method:"PATCH",body:JSON.stringify(e)}),delete:()=>h("/profile",{method:"DELETE"}),getWithScore:e=>h(`/profile/${e}`)},emotional:{get:()=>h("/emotional"),create:e=>h("/emotional",{method:"POST",body:JSON.stringify(e)}),update:e=>h("/emotional",{method:"PATCH",body:JSON.stringify(e)}),delete:()=>h("/emotional",{method:"DELETE"})},preferences:{get:()=>h("/preferences"),create:e=>h("/preferences",{method:"POST",body:JSON.stringify(e)}),update:e=>h("/preferences",{method:"PATCH",body:JSON.stringify(e)})},feed:{get:(e={})=>{const t=new URLSearchParams(e).toString();return h(`/feed${t?"?"+t:""}`)},preview:e=>h(`/feed/${e}/preview`)},swipe:{swipe:e=>h("/swipe",{method:"POST",body:JSON.stringify(e)}),history:(e={})=>h(`/swipe/history?${new URLSearchParams(e)}`)},matches:{list:()=>h("/matches"),unmatch:e=>h("/matches/unmatch",{method:"POST",body:JSON.stringify({match_id:e})}),get:e=>h(`/matches/${e}`)},block:{block:e=>h("/block",{method:"POST",body:JSON.stringify(e)}),unblock:e=>h(`/block/${e}`,{method:"DELETE"}),list:()=>h("/block")},report:{report:e=>h("/report",{method:"POST",body:JSON.stringify(e)})},seed:(e=30)=>h("/api/seed",{method:"POST",body:JSON.stringify({count:e})})},z={welcome:{auth:!1},signup:{auth:!1},onboarding:{auth:!0},swipe:{auth:!0},matches:{auth:!0},matchDetail:{auth:!0,param:"matchId"},profile:{auth:!0},settings:{auth:!0}};let R=null,W=null,D={};function ge(){const e=window.location.hash.slice(1)||"welcome",[t,i]=e.split("?"),o={};return i&&new URLSearchParams(i).forEach((a,s)=>o[s]=a),{path:t,params:o}}function X(e){for(const[t,i]of Object.entries(z))if(i.param){const o=t.replace(i.param,"([^/]+)"),a=new RegExp(`^${o}$`),s=e.match(a);if(s)return{name:t,config:i,paramValue:s[1]}}else if(e===t)return{name:t,config:i,paramValue:null};return{name:"welcome",config:z.welcome,paramValue:null}}async function xe(e,t={}){const{name:i,config:o,paramValue:a}=X(e);if(o.auth&&!localStorage.getItem("access_token")){window.location.hash="#welcome";return}R=e,W=i,D={...t},a&&(D[Object.keys(z[i]||{})[0]||"id"]=a),window.location.hash=`#${e}${Object.keys(t).length?"?"+new URLSearchParams(t).toString():""}`}function ke(){window.addEventListener("hashchange",async()=>{const{path:s,params:n}=ge(),{name:c,config:p,paramValue:m}=X(s);if(p.auth&&!localStorage.getItem("access_token")){window.location.hash="#welcome";return}R=s,W=c,D={...n},m&&(D[Object.keys(z[c]||{})[0]||"id"]=m)});const{path:e,params:t}=ge(),{name:i,config:o,paramValue:a}=X(e);R=e,W=i,D={...t},a&&(D[Object.keys(z[i]||{})[0]||"id"]=a)}const f={get currentRoute(){return R},get currentScreen(){return W},get params(){return D},navigate:xe,init:ke,onNavigate:null},Z=new Set;let C=null;function Q(){Z.forEach(e=>e(C))}const I={get user(){return C},setUser(e){C=e,e?localStorage.setItem("user",JSON.stringify(e)):localStorage.removeItem("user"),Q()},async loadUser(){const e=localStorage.getItem("user");if(e)try{return C=JSON.parse(e),Q(),C}catch{localStorage.removeItem("user")}return null},clearUser(){C=null,localStorage.removeItem("user"),Q()},onAuthChange(e){return Z.add(e),C&&e(C),()=>Z.delete(e)}};function Ee(){if("serviceWorker"in navigator){let o=function(){if(document.getElementById("installPrompt"))return;const s=document.createElement("button");s.id="installPrompt",s.className="btn btn-primary",s.style.position="fixed",s.style.bottom="calc(var(--tab-bar-height) + var(--safe-bottom) + 16px)",s.style.left="50%",s.style.transform="translateX(-50%)",s.style.zIndex="500",s.textContent="Install Frequency",s.addEventListener("click",async()=>{if(i){i.prompt();const{outcome:n}=await i.userChoice;n==="accepted"&&console.log("User accepted install"),i=null,a()}}),document.body.appendChild(s)},a=function(){const s=document.getElementById("installPrompt");s&&s.remove()};var e=o,t=a;window.addEventListener("load",async()=>{try{const s=await navigator.serviceWorker.register("/sw.js");console.log("Service Worker registered:",s.scope),s.addEventListener("updatefound",()=>{const n=s.installing;n.addEventListener("statechange",()=>{n.state==="installed"&&navigator.serviceWorker.controller&&confirm("A new version of Frequency is available. Reload to update?")&&window.location.reload()})})}catch(s){console.log("Service Worker registration failed:",s)}});let i;window.addEventListener("beforeinstallprompt",s=>{s.preventDefault(),i=s,o()}),window.addEventListener("appinstalled",()=>{console.log("PWA installed"),a(),i=null})}}function b(e,t,i="success"){e.textContent="",e.className=`toast show ${i}`;const o=document.createElementNS("http://www.w3.org/2000/svg","svg");o.setAttribute("class","toast-icon"),o.setAttribute("viewBox","0 0 24 24"),o.setAttribute("fill","none"),o.setAttribute("stroke","currentColor"),o.setAttribute("stroke-width","2"),o.setAttribute("stroke-linecap","round"),o.setAttribute("stroke-linejoin","round"),i==="success"?o.innerHTML='<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>':i==="error"?o.innerHTML='<circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>':o.innerHTML='<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>';const a=document.createElement("span");a.textContent=t,e.appendChild(o),e.appendChild(a),setTimeout(()=>{e.classList.remove("show")},4e3)}async function Se(){return`
    <div class="screen active auth-screen" id="welcomeScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Welcome to Frequency</h1>
      <p class="auth-subtitle">Find people who get you. Match on taste, connect on depth.</p>
      <div class="auth-form">
        <form id="loginForm">
          <div class="input-group">
            <label class="input-label" for="email">Email</label>
            <input type="email" id="email" name="email" placeholder="you@example.com" required autocomplete="email">
          </div>
          <div class="input-group">
            <label class="input-label" for="password">Password</label>
            <input type="password" id="password" name="password" placeholder="••••••••" required autocomplete="current-password">
          </div>
          <button type="submit" class="btn btn-primary btn-block">Sign In</button>
        </form>
        <div class="auth-divider">or</div>
        <button type="button" class="btn btn-secondary btn-block" id="btnSignup">Create Account</button>
      </div>
      <p class="auth-footer">By continuing, you agree to our <a href="#">Terms</a> and <a href="#">Privacy Policy</a>.</p>
    </div>
  `}async function Le(){return`
    <div class="screen active auth-screen" id="signupScreen">
      <svg class="auth-logo" viewBox="0 0 128 128" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect width="128" height="128" rx="28" fill="#1a1a2e"/>
        <path d="M32 64 Q32 40 56 40 Q80 40 80 64 Q80 88 56 88 Q32 88 32 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 64 Q72 48 88 48 Q104 48 104 64 Q104 80 88 80 Q72 80 72 64 Z" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M56 40 Q56 24 72 24 Q88 24 88 40" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <path d="M72 88 Q72 104 88 104 Q104 104 104 88" fill="none" stroke="#e8e8e8" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="44" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="44" cy="76" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="52" r="3" fill="#e8e8e8"/>
        <circle cx="96" cy="76" r="3" fill="#e8e8e8"/>
      </svg>
      <h1 class="auth-title">Create Your Account</h1>
      <p class="auth-subtitle">Takes about 2 minutes. You must be 18+ to join.</p>
      <div class="auth-form">
        <form id="signupForm" novalidate>
          <div class="input-group">
            <label class="input-label" for="email">Email</label>
            <input type="email" id="email" name="email" placeholder="you@example.com" required autocomplete="email">
          </div>
          <div class="input-group">
            <label class="input-label" for="password">Password</label>
            <input type="password" id="password" name="password" placeholder="At least 8 characters" required minlength="8" autocomplete="new-password">
            <p class="input-hint">Must be at least 8 characters</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="firstName">First Name</label>
            <input type="text" id="firstName" name="first_name" placeholder="Alex" required maxlength="50" autocomplete="given-name">
          </div>
          <div class="input-group">
            <label class="input-label" for="dob">Date of Birth</label>
            <input type="date" id="dob" name="date_of_birth" required max="">
            <p class="input-hint">You must be 18 or older</p>
          </div>
          <div class="input-group">
            <label class="input-label" for="city">City</label>
            <input type="text" id="city" name="city" placeholder="New York" required maxlength="100" autocomplete="address-level2">
          </div>
          <div class="input-group">
            <label class="input-label" for="gender">Gender</label>
            <select id="gender" name="gender" required>
              <option value="">Select...</option>
              <option value="woman">Woman</option>
              <option value="man">Man</option>
              <option value="nonbinary">Non-binary</option>
              <option value="other">Other</option>
              <option value="prefer_not">Prefer not to say</option>
            </select>
          </div>
          <button type="submit" class="btn btn-primary btn-block">Create Account</button>
        </form>
      </div>
      <p class="auth-footer">Already have an account? <a href="#" id="linkLogin">Sign in</a></p>
    </div>
  `}function Be(){const e=document.getElementById("loginForm"),t=document.getElementById("btnSignup");e&&e.addEventListener("submit",async i=>{i.preventDefault();const o=new FormData(e),a=Object.fromEntries(o),s=e.querySelector('button[type="submit"]');s.disabled=!0,s.textContent="Signing in...";try{const n=await y.auth.login(a);localStorage.setItem("access_token",n.access_token),localStorage.setItem("refresh_token",n.refresh_token||""),I.setUser({id:n.user_id,first_name:n.first_name}),b("Welcome back!"),f.navigate("onboarding")}catch(n){b(n.message,"error")}finally{s.disabled=!1,s.textContent="Sign In"}}),t&&t.addEventListener("click",()=>f.navigate("signup"))}function $e(){const e=document.getElementById("signupForm"),t=document.getElementById("linkLogin"),i=document.getElementById("dob");if(i){const o=new Date,a=new Date(o.getFullYear()-18,o.getMonth(),o.getDate());i.max=a.toISOString().split("T")[0]}e&&e.addEventListener("submit",async o=>{o.preventDefault();const a=new FormData(e),s=Object.fromEntries(a),n=e.querySelector('button[type="submit"]');n.disabled=!0,n.textContent="Creating account...";try{const c=await y.auth.signup(s);localStorage.setItem("access_token",c.access_token),localStorage.setItem("refresh_token",c.refresh_token||""),I.setUser({id:c.user_id,first_name:c.first_name}),b("Account created! Let's set up your profile."),f.navigate("onboarding")}catch(c){b(c.message,"error")}finally{n.disabled=!1,n.textContent="Create Account"}}),t&&t.addEventListener("click",o=>{o.preventDefault(),f.navigate("welcome")})}const he=[{key:"music",label:"Music",hint:"Artists, genres, albums, songs"},{key:"movies",label:"Movies",hint:"Films, directors, franchises"},{key:"books",label:"Books",hint:"Authors, series, genres"},{key:"tv_shows",label:"TV Shows",hint:"Series, streaming shows"},{key:"podcasts",label:"Podcasts",hint:"Shows, hosts, topics"},{key:"games",label:"Games",hint:"Video games, board games"},{key:"food",label:"Food & Drink",hint:"Cuisines, dishes, restaurants"},{key:"travel",label:"Travel",hint:"Destinations, trip styles"},{key:"hobbies",label:"Hobbies",hint:"Activities, crafts, interests"},{key:"values",label:"Values",hint:"What matters to you"}],_e=[{value:1,label:"Nice to have"},{value:2,label:"Somewhat important"},{value:3,label:"Important"},{value:4,label:"Very important"},{value:5,label:"Essential"}];let x={about:{first_name:"",bio:""},photos:[],tastes:{},emotional:{easy_situations:[],hard_situations:[]}},M=0;const V=["about","photos","tastes","emotional"];async function Ie(){x={about:{first_name:"",bio:""},photos:[],tastes:{},emotional:{easy_situations:[],hard_situations:[]}},M=0;const e=I.user;e!=null&&e.first_name&&(x.about.first_name=e.first_name);try{const t=await y.profile.get();t&&he.forEach(i=>{var o,a;(a=(o=t[i.key])==null?void 0:o.items)!=null&&a.length&&(x.tastes[i.key]=t[i.key].items.map((s,n)=>{var c,p;return{name:s,weight:((p=(c=t[i.key])==null?void 0:c.weights)==null?void 0:p[s])||3}}))})}catch{}try{const t=await y.emotional.get();t&&(x.emotional.easy_situations=t.easy_situations||[],x.emotional.hard_situations=t.hard_situations||[])}catch{}return`
    <div class="screen active" id="onboardingScreen">
      <div class="page">
        <div class="onboarding-progress" role="progressbar" aria-valuenow="1" aria-valuemin="1" aria-valuemax="4" aria-label="Onboarding progress">
          <div class="onboarding-progress-step active" data-step="0"></div>
          <div class="onboarding-progress-step" data-step="1"></div>
          <div class="onboarding-progress-step" data-step="2"></div>
          <div class="onboarding-progress-step" data-step="3"></div>
        </div>

        <div class="onboarding-step active" data-step="0" id="stepAbout">
          <h2 class="onboarding-title">About You</h2>
          <p class="onboarding-subtitle">Help others get to know you. You can update this later.</p>
          <form id="aboutForm">
            <div class="input-group">
              <label class="input-label" for="firstName">First Name</label>
              <input type="text" id="firstName" name="first_name" value="${B(x.about.first_name)}" maxlength="50" required autocomplete="given-name">
            </div>
            <div class="input-group">
              <label class="input-label" for="bio">Short Bio</label>
              <textarea id="bio" name="bio" rows="4" placeholder="A few words about yourself..." maxlength="300" autocomplete="off">${B(x.about.bio)}</textarea>
              <p class="input-hint"><span id="bioCount">${x.about.bio.length}</span>/300 characters</p>
            </div>
          </form>
        </div>

        <div class="onboarding-step" data-step="1" id="stepPhotos">
          <h2 class="onboarding-title">Photos</h2>
          <p class="onboarding-subtitle">Add at least one photo. Profiles with photos get 3x more matches.</p>
          <div class="photo-grid" id="photoGrid">
            <button type="button" class="photo-slot add-photo" id="addPhotoBtn" aria-label="Add photo">
              <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="5" x2="12" y2="19"></line><line x1="5" y1="12" x2="19" y2="12"></line></svg>
              <span>Add Photo</span>
            </button>
          </div>
          <input type="file" id="photoInput" accept="image/*" capture="environment" style="display:none;" multiple>
        </div>

        <div class="onboarding-step" data-step="2" id="stepTastes">
          <h2 class="onboarding-title">Your Tastes</h2>
          <p class="onboarding-subtitle">Add things you love. For each, pick how much it matters — this shapes your matches.</p>
          <div id="tasteCategories">
            ${he.map((t,i)=>`
              <div class="taste-category" data-category="${t.key}">
                <div class="taste-category-header">
                  <span class="taste-category-title">${t.label}</span>
                  <span class="taste-category-hint">${t.hint}</span>
                </div>
                <div class="taste-tags" id="tags-${t.key}" data-category="${t.key}" role="list" aria-label="${t.label} items">
                  ${(x.tastes[t.key]||[]).map((o,a)=>`
                    <span class="taste-tag selected" data-name="${B(o.name)}" data-weight="${o.weight}" role="listitem">
                      ${B(o.name)}
                      <span class="taste-tag-remove" data-category="${t.key}" data-name="${B(o.name)}" aria-label="Remove ${B(o.name)}">
                        <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
                      </span>
                    </span>
                  `).join("")}
                </div>
                <div class="taste-input-row">
                  <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                    <input type="text" class="taste-input-field" placeholder="Add ${t.label.toLowerCase()}..." data-category="${t.key}" aria-label="Add ${t.label.toLowerCase()}">
                  </div>
                  <select class="weight-select input-group" style="margin-bottom:0;" data-category="${t.key}" aria-label="How much this matters">
                    ${_e.map(o=>`<option value="${o.value}" ${o.value===3?"selected":""}>${o.label}</option>`).join("")}
                  </select>
                </div>
              </div>
            `).join("")}
          </div>
        </div>

        <div class="onboarding-step" data-step="3" id="stepEmotional">
          <h2 class="onboarding-title">What Helps You</h2>
          <p class="onboarding-subtitle">Optional — these answers are <strong>private</strong> and <strong>never shown to anyone</strong>. They only improve match quality.</p>

          <div class="privacy-note" role="note">
            <svg class="privacy-note-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
            <div class="privacy-note-text">Your answers here are <strong>only used for compatibility simulation</strong>. No other user will ever see them — not your matches, not anyone. You can skip any question.</div>
          </div>

          <div class="emotional-question">
            <label class="emotional-question-label">Things I find easy / energizing</label>
            <p class="emotional-question-hint">Situations where you feel comfortable, confident, or recharged. Examples: "Deep 1-on-1 conversations", "Planning trips with friends", "Learning something new alone", "Hosting dinner parties".</p>
            <div class="taste-tags" id="easyTags" role="list" aria-label="Easy situations">
              ${x.emotional.easy_situations.map(t=>`
                <span class="taste-tag selected" data-name="${B(t)}" role="listitem">${B(t)}<span class="taste-tag-remove" data-type="easy" data-name="${B(t)}" aria-label="Remove ${B(t)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span></span>
              `).join("")}
            </div>
            <div class="taste-input-row">
              <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                <input type="text" class="taste-input-field" id="easyInput" placeholder="Add an easy situation..." aria-label="Add an easy situation">
              </div>
            </div>
          </div>

          <div class="emotional-question">
            <label class="emotional-question-label">Things I find hard / draining</label>
            <p class="emotional-question-hint">Situations that stress you out or take energy. For each, say how hard (1–5) and what helps. Examples: "Large parties — 4 — Having a quiet corner to recharge", "Conflict with partner — 5 — Taking 20 min space then checking in gently".</p>
            <div id="hardSituations">
              ${x.emotional.hard_situations.map((t,i)=>`
                <div class="hard-situation" data-index="${i}">
                  <div class="hard-situation-header">
                    <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" value="${B(t.situation)}" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
                    <button type="button" class="hard-situation-remove" data-index="${i}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
                  </div>
                  <div class="hard-situation-row">
                    <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                      <input type="number" class="hard-trait-input" min="1" max="5" value="${t.trait_rating}" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
                    </div>
                    <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
                      <input type="text" class="hard-helps-input" value="${B(t.what_helps)}" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
                    </div>
                  </div>
                </div>
              `).join("")}
            </div>
            <button type="button" class="btn btn-secondary" id="addHardBtn" style="width:auto;">+ Add another</button>
          </div>
        </div>

        <div style="display:flex; gap:12px; margin-top:24px; padding-top:16px; border-top:1px solid var(--color-border);">
          <button type="button" class="btn btn-secondary" id="btnBack" style="flex:1;">Back</button>
          <button type="button" class="btn btn-primary" id="btnNext" style="flex:1;">Next</button>
        </div>
      </div>
    </div>
  `}function Me(){const e=document.querySelectorAll(".onboarding-step"),t=document.querySelectorAll(".onboarding-progress-step"),i=document.getElementById("btnBack"),o=document.getElementById("btnNext"),a=document.getElementById("bio"),s=document.getElementById("bioCount");function n(l){M=l,e.forEach((r,d)=>{r.classList.toggle("active",d===l),r.hidden=d!==l}),t.forEach((r,d)=>{r.classList.toggle("active",d===l),r.classList.toggle("complete",d<l)}),i.style.display=l===0?"none":"inline-flex",o.textContent=l===V.length-1?"Finish":"Next",document.querySelector(".onboarding-progress").setAttribute("aria-valuenow",l+1)}function c(l){const r=V[l];r==="about"?(x.about.first_name=document.getElementById("firstName").value.trim(),x.about.bio=document.getElementById("bio").value.trim()):r==="tastes"?document.querySelectorAll(".taste-tag.selected").forEach(d=>{const g=d.dataset.category;x.tastes[g]||(x.tastes[g]=[]),x.tastes[g].find(_=>_.name===d.dataset.name)||x.tastes[g].push({name:d.dataset.name,weight:parseInt(d.dataset.weight)})}):r==="emotional"&&(x.emotional.easy_situations=Array.from(document.querySelectorAll("#easyTags .taste-tag.selected")).map(d=>d.dataset.name),x.emotional.hard_situations=[],document.querySelectorAll(".hard-situation").forEach(d=>{const g=d.querySelector(".hard-situation-input").value.trim(),S=parseInt(d.querySelector(".hard-trait-input").value)||3,_=d.querySelector(".hard-helps-input").value.trim();g&&x.emotional.hard_situations.push({situation:g,trait_rating:S,what_helps:_})}))}async function p(l){return l===0&&!document.getElementById("firstName").value.trim()?(b("Please enter your name","error"),!1):!0}o.addEventListener("click",async()=>{await p(M)&&(c(M),M<V.length-1?n(M+1):await Te())}),i.addEventListener("click",()=>{c(M),M>0&&n(M-1)}),a&&s&&a.addEventListener("input",()=>s.textContent=a.value.length);const m=document.getElementById("addPhotoBtn"),v=document.getElementById("photoInput"),w=document.getElementById("photoGrid");m==null||m.addEventListener("click",()=>v==null?void 0:v.click()),v==null||v.addEventListener("change",l=>{Array.from(l.target.files).forEach(r=>{if(r.type.startsWith("image/")){const d=new FileReader;d.onload=g=>{const S=document.createElement("div");S.className="photo-slot",S.innerHTML=`<img src="${g.target.result}" alt="Profile photo"><button type="button" class="photo-remove" aria-label="Remove photo"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>`,S.querySelector(".photo-remove").addEventListener("click",()=>S.remove()),w.insertBefore(S,m)},d.readAsDataURL(r)}}),v.value=""}),document.querySelectorAll(".taste-input-field").forEach(l=>{l.addEventListener("keydown",r=>{if(r.key==="Enter"){r.preventDefault();const d=l.dataset.category,g=document.querySelector(`.weight-select[data-category="${d}"]`).value,S=l.value.trim();if(!S)return;Ce(d,S,g),l.value=""}})}),document.querySelectorAll(".taste-tag-remove[data-category]").forEach(l=>{l.addEventListener("click",()=>{var g;const r=l.dataset.category,d=l.dataset.name;(g=document.querySelector(`.taste-tag[data-category="${r}"][data-name="${d}"]`))==null||g.remove()})});const L=document.getElementById("easyInput");L==null||L.addEventListener("keydown",l=>{if(l.key==="Enter"){l.preventDefault();const r=L.value.trim();if(!r)return;Ae(r),L.value=""}}),document.querySelectorAll('.taste-tag-remove[data-type="easy"]').forEach(l=>{l.addEventListener("click",()=>{var r;(r=document.querySelector(`.taste-tag[data-name="${l.dataset.name}"]`))==null||r.remove()})});const k=document.getElementById("addHardBtn"),E=document.getElementById("hardSituations");let u=document.querySelectorAll(".hard-situation").length;k==null||k.addEventListener("click",()=>{const l=document.createElement("div");l.className="hard-situation",l.dataset.index=u,l.innerHTML=`
      <div class="hard-situation-header">
        <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
        <button type="button" class="hard-situation-remove" data-index="${u}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
      </div>
      <div class="hard-situation-row">
        <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
          <input type="number" class="hard-trait-input" min="1" max="5" value="3" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
        </div>
        <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
          <input type="text" class="hard-helps-input" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
        </div>
      </div>
    `,E.appendChild(l),l.querySelector(".hard-situation-remove").addEventListener("click",()=>l.remove()),u++}),document.querySelectorAll(".hard-situation-remove").forEach(l=>{l.addEventListener("click",()=>{var r;return(r=l.closest(".hard-situation"))==null?void 0:r.remove()})}),n(0)}function Ce(e,t,i){const o=document.getElementById(`tags-${e}`);if(o.querySelector(`[data-name="${B(t)}"]`))return;const a=document.createElement("span");a.className="taste-tag selected",a.dataset.category=e,a.dataset.name=t,a.dataset.weight=i,a.innerHTML=`${B(t)}<span class="taste-tag-remove" data-category="${e}" data-name="${B(t)}" aria-label="Remove ${B(t)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`,o.appendChild(a),a.querySelector(".taste-tag-remove").addEventListener("click",()=>a.remove())}function Ae(e){const t=document.getElementById("easyTags");if(t.querySelector(`[data-name="${B(e)}"]`))return;const i=document.createElement("span");i.className="taste-tag selected",i.dataset.name=e,i.innerHTML=`${B(e)}<span class="taste-tag-remove" data-type="easy" data-name="${B(e)}" aria-label="Remove ${B(e)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`,t.appendChild(i),i.querySelector(".taste-tag-remove").addEventListener("click",()=>i.remove())}async function Te(){const e=document.getElementById("btnNext");e.disabled=!0,e.textContent="Saving...";try{await y.profile.create({...x.about});for(const[t,i]of Object.entries(x.tastes)){const o={[t]:{items:i.map(a=>a.name),weights:Object.fromEntries(i.map(a=>[a.name,a.weight]))}};await y.profile.update(o)}(x.emotional.easy_situations.length||x.emotional.hard_situations.length)&&await y.emotional.create(x.emotional),await y.preferences.create({min_age:18,max_age:99,genders_of_interest:["everyone"]}),b("Profile saved! Finding your matches..."),f.navigate("swipe")}catch(t){b(t.message,"error")}finally{e.disabled=!1,e.textContent="Finish"}}function B(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}let J=null,j=!1,ye=0,P=0,fe=0;async function Pe(){return`
    <div class="screen active" id="swipeScreen">
      <div class="page" style="padding-bottom: calc(var(--space-8) + 80px);">
        <div id="cardContainer"></div>
        <div class="empty-state" id="emptyState" style="display:none;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <h3>No one new right now</h3>
          <p>You've seen everyone available. Check back later or invite friends!</p>
          <button class="btn btn-primary" id="btnSeed" style="margin-top:16px; width:auto;">Add Demo Users</button>
        </div>
        <div class="loading" id="loading" style="display:none;">
          <div class="loading-spinner"></div>
          <p>Loading...</p>
        </div>

        <div class="swipe-actions" id="swipeActions" style="display:none;">
          <button class="swipe-btn swipe-btn-left" id="btnLeft" aria-label="Pass (Left arrow)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="19" y1="12" x2="5" y2="12"></line><polyline points="12 19 5 12 12 5"></polyline></svg>
          </button>
          <button class="swipe-btn swipe-btn-super" id="btnSuper" aria-label="Super Like (Up arrow)" title="Super Like">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 2v20M17 7l-5 5-5-5"></path></svg>
          </button>
          <button class="swipe-btn swipe-btn-right" id="btnRight" aria-label="Like (Right arrow)">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="5" y1="12" x2="19" y2="12"></line><polyline points="12 5 19 12 12 19"></polyline></svg>
          </button>
        </div>

        <div class="keyboard-hint" id="keyboardHint">← Pass · → Like · ↑ Super Like</div>
      </div>

      <div class="super-like-tooltip" id="superLikeTooltip" role="tooltip">Super Like — they'll see you first</div>
    </div>
  `}function He(){const e=document.getElementById("cardContainer"),t=document.getElementById("emptyState"),i=document.getElementById("loading"),o=document.getElementById("swipeActions"),a=document.getElementById("btnLeft"),s=document.getElementById("btnRight"),n=document.getElementById("btnSuper"),c=document.getElementById("btnSeed");document.getElementById("keyboardHint");const p=document.getElementById("superLikeTooltip");function m(r){i.style.display=r?"flex":"none",e.style.display=r?"none":"block",o.style.display=r?"none":"flex",t.style.display="none"}function v(){a.disabled=!1,s.disabled=!1,n.disabled=!1}function w(){a.disabled=!0,s.disabled=!0,n.disabled=!0}async function L(){var r;m(!0);try{const d=await y.feed.get({limit:1});m(!1),((r=d.items)==null?void 0:r.length)>0?(k(d.items[0]),t.style.display="none"):(e.innerHTML="",t.style.display="flex",o.style.display="none")}catch{m(!1),b("Failed to load feed","error"),t.style.display="flex"}}function k(r){var N,K,ee,te,ae,se,ne,ie,oe,re,le,ce,de,ue,pe,me,ve;J=r;const d=r.user,g=r.profile;r.is_provisional;const S=r.simulation_score??r.taste_score;r.match_reasons;const _=(((K=(N=g.music)==null?void 0:N.items)==null?void 0:K.slice(0,3))||[]).concat(((te=(ee=g.movies)==null?void 0:ee.items)==null?void 0:te.slice(0,2))||[]).concat(((se=(ae=g.games)==null?void 0:ae.items)==null?void 0:se.slice(0,2))||[]).concat(((ie=(ne=g.books)==null?void 0:ne.items)==null?void 0:ie.slice(0,2))||[]).filter(Boolean).slice(0,6).map(be=>`<span class="chip chip-primary">${H(be)}</span>`).join(""),$=[`What's your favorite ${((re=(oe=g.music)==null?void 0:oe.items)==null?void 0:re[0])||"song"} lately?`,`I see you like ${((ce=(le=g.movies)==null?void 0:le.items)==null?void 0:ce[0])||((ue=(de=g.games)==null?void 0:de.items)==null?void 0:ue[0])||"that"} — what got you into it?`,`Best ${((me=(pe=g.travel)==null?void 0:pe.items)==null?void 0:me[0])||"trip"} you've ever taken?`,"If you could master any skill instantly, what would it be?","What's a small thing that made your day recently?"],A=$[Math.floor(Math.random()*$.length)],T=((ve=d.first_name)==null?void 0:ve.charAt(0).toUpperCase())||"?";e.innerHTML=`
      <div class="swipe-card" id="swipeCard" role="button" tabindex="0" aria-label="${H(d.first_name)}, ${d.age}, ${Math.round(S)}% match">
        <div class="swipe-card-image" style="background: linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%); display:flex; align-items:center; justify-content:center; color:var(--color-text-muted); font-size:64px; font-weight:700;">${T}</div>
        <div class="swipe-card-content">
          <div class="swipe-card-header">
            <div>
              <h2 class="swipe-card-name">${H(d.first_name)}<span class="swipe-card-age">${d.age}</span></h2>
              <div style="font-size:var(--text-sm); color:var(--color-text-muted); margin-top:4px;">${H(d.city)} · ${H(d.gender)}</div>
            </div>
            <span class="swipe-card-match">${Math.round(S)}% match</span>
          </div>
          ${g.bio?`<p class="swipe-card-bio">${H(g.bio)}</p>`:""}
          ${_?`<div class="swipe-card-chips">${_}</div>`:""}
          <div class="swipe-card-starter">💬 ${H(A)}</div>
        </div>
      </div>
    `,v(),E()}function E(){const r=document.getElementById("swipeCard");if(!r)return;let d=!1;const g=$=>{j||(d=!0,ye=$,P=0,fe=Date.now(),r.style.transition="none",r.style.willChange="transform")},S=$=>{if(!d||j)return;P=$-ye;const A=window.innerWidth*.4,T=Math.max(-A,Math.min(A,P)),N=T/A*25;r.style.transform=`translateX(${T}px) rotate(${N}deg)`,Math.abs(T)>60&&(r.style.boxShadow=T>0?"0 12px 40px rgba(16, 185, 129, 0.3)":"0 12px 40px rgba(239, 68, 68, 0.3)")},_=()=>{if(!d||j)return;d=!1,r.style.transition="transform 0.3s cubic-bezier(0.16, 1, 0.3, 1)",r.style.willChange="auto";const $=window.innerWidth*.25,A=Math.abs(P)/(Date.now()-fe);if((Math.abs(P)>$||A>.5)&&Math.abs(P)>60){const N=P>0?"right":"left";u(N)}else r.style.transform="",r.style.boxShadow=""};r.addEventListener("mousedown",$=>g($.clientX)),r.addEventListener("touchstart",$=>g($.touches[0].clientX),{passive:!0}),window.addEventListener("mousemove",$=>S($.clientX)),window.addEventListener("touchmove",$=>S($.touches[0].clientX),{passive:!0}),window.addEventListener("mouseup",_),window.addEventListener("touchend",_)}function u(r){j=!0,w();const d=document.getElementById("swipeCard");d&&(d.classList.add(`swiping-${r}`),setTimeout(()=>{l(r)},250))}async function l(r){var d,g;if(J)try{const S=await y.swipe.swipe({swiped_user_id:J.user.id,direction:r});S.is_match?(b(`🎉 It's a match with ${((g=(d=S.match)==null?void 0:d.other_user)==null?void 0:g.first_name)||"someone"}!`,"success"),setTimeout(()=>f.navigate("matches"),1500)):L()}catch(S){b(S.message,"error");const _=document.getElementById("swipeCard");_&&(_.classList.remove(`swiping-${r}`),_.style.transform="",_.style.boxShadow=""),v(),j=!1}}a==null||a.addEventListener("click",()=>u("left")),s==null||s.addEventListener("click",()=>u("right")),n==null||n.addEventListener("click",()=>u("super")),c==null||c.addEventListener("click",async()=>{c.disabled=!0,c.textContent="Adding...";try{await y.seed(30),b("Added demo users!"),L()}catch(r){b(r.message,"error")}finally{c.disabled=!1,c.textContent="Add Demo Users"}}),n==null||n.addEventListener("mouseenter",()=>p.classList.add("show")),n==null||n.addEventListener("mouseleave",()=>p.classList.remove("show")),n==null||n.addEventListener("touchstart",()=>p.classList.add("show"),{passive:!0}),n==null||n.addEventListener("touchend",()=>setTimeout(()=>p.classList.remove("show"),2e3)),document.addEventListener("keydown",r=>{f.currentScreen==="swipe"&&(r.target.tagName==="INPUT"||r.target.tagName==="TEXTAREA"||j||(r.key==="ArrowLeft"?u("left"):r.key==="ArrowRight"?u("right"):r.key==="ArrowUp"&&u("super")))}),L()}function H(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function qe(){return`
    <div class="screen active" id="matchesScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">Matches</h1>
        </div>
        <div id="matchesContainer"></div>
        <div class="empty-state" id="emptyState" style="display:none;">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          <h3>No matches yet</h3>
          <p>Start swiping to find people who get you. When you both like each other, you'll match.</p>
        </div>
      </div>
    </div>
  `}async function De(){const e=document.getElementById("matchesContainer"),t=document.getElementById("emptyState");async function i(){var o,a,s,n,c,p;try{const v=(await y.matches.list()).matches||[];if(v.length===0){e.innerHTML="",t.style.display="flex";return}t.style.display="none",e.innerHTML=v.map(w=>`
        <a href="#matchDetail?matchId=${w.id}" class="match-item" data-match-id="${w.id}">
          <div class="match-item-avatar">
            <div class="avatar">${F(w.other_user.first_name.charAt(0).toUpperCase())}</div>
            <span class="match-item-badge">${Math.round(w.compatibility_score)}%</span>
          </div>
          <div class="match-item-info">
            <div class="match-item-name">${F(w.other_user.first_name)}</div>
            <div class="match-item-meta">
              <span class="match-item-score">${w.other_user.age} · ${F(w.other_user.city)}</span>
              <span class="match-item-score">${Math.round(w.compatibility_score)}% match</span>
            </div>
            <div class="match-item-chips" id="chips-${w.id}"></div>
          </div>
        </a>
      `).join("");for(const w of v)try{const k=(await y.feed.preview(w.other_user.id)).profile,E=(((a=(o=k.music)==null?void 0:o.items)==null?void 0:a.slice(0,2))||[]).concat(((n=(s=k.movies)==null?void 0:s.items)==null?void 0:n.slice(0,1))||[]).concat(((p=(c=k.games)==null?void 0:c.items)==null?void 0:p.slice(0,1))||[]).filter(Boolean).slice(0,4).map(u=>`<span class="chip match-item-chip">${F(u)}</span>`).join("");document.getElementById(`chips-${w.id}`).innerHTML=E}catch{}}catch{b("Failed to load matches","error")}}i()}function F(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function Ne(){return f.params.matchId?`
    <div class="screen active" id="matchDetailScreen">
      <div class="page">
        <div id="matchDetailContent">
          <div class="loading" style="display:flex; flex-direction:column; align-items:center; justify-content:center; padding:60px 20px;">
            <div class="loading-spinner"></div>
            <p>Loading match...</p>
          </div>
        </div>
      </div>
    </div>
  `:(f.navigate("matches"),"")}async function je(){const e=f.params.matchId,t=document.getElementById("matchDetailContent");if(!e){f.navigate("matches");return}async function i(){var a;try{const s=await y.matches.get(e);o(s)}catch(s){t.innerHTML=`
        <div class="empty-state">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
          <h3>Could not load match</h3>
          <p>${s.message}</p>
          <button class="btn btn-primary" id="btnBackMatches" style="margin-top:16px; width:auto;">Back to Matches</button>
        </div>
      `,(a=document.getElementById("btnBackMatches"))==null||a.addEventListener("click",()=>f.navigate("matches"))}}function o(a){var L,k,E;const s=a.user,n=a.profile,c=a.simulation_score??a.taste_score,p=a.simulation_score===void 0||a.simulation_score===null,m=[];Oe.forEach(u=>{var r;(((r=n[u])==null?void 0:r.items)||[]).forEach(d=>{m.includes(d)||m.push(d)})});const v=m.slice(0,8).map(u=>`<span class="chip chip-primary">${q(u)}</span>`).join(""),w="What's something you've been really into lately?";t.innerHTML=`
      <div class="card">
        <div class="card-header">
          <div style="display:flex; align-items:center; gap:16px;">
            <div class="avatar avatar-xl">${q(s.first_name.charAt(0).toUpperCase())}</div>
            <div>
              <h2 style="font-size:var(--text-2xl); font-weight:700;">${q(s.first_name)}<span style="font-weight:500; color:var(--color-text-muted); margin-left:8px;">${s.age}</span></h2>
              <div style="color:var(--color-text-muted); margin-top:4px;">${q(s.city)} · ${q(s.gender)}</div>
            </div>
          </div>
        </div>
        <div class="card-body">
          <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; padding-bottom:16px; border-bottom:1px solid var(--color-border);">
            <span class="badge badge-match">${Math.round(c)}% ${p?"(taste)":"match"}</span>
            <span style="font-size:var(--text-sm); color:var(--color-text-muted);">Matched ${ze(a.matched_at)}</span>
          </div>

          ${n.bio?`<p style="margin-bottom:20px; line-height:var(--leading-relaxed);">${q(n.bio)}</p>`:""}

          ${v?`
            <div style="margin-bottom:20px;">
              <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:12px; text-transform:uppercase; letter-spacing:0.5px;">Shared interests</div>
              <div style="display:flex; flex-wrap:wrap; gap:8px;">${v}</div>
            </div>
          `:""}

          <div style="padding:16px; background:var(--color-bg-muted); border:1px solid var(--color-border); border-radius:var(--radius-md); margin-bottom:20px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Conversation starter</div>
            <p style="font-size:var(--text-base); color:var(--color-text);">"${q(w)}"</p>
          </div>

          <div style="display:flex; gap:12px;">
            <button class="btn btn-primary btn-block" id="btnMessage" style="flex:1;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
              Message
            </button>
            <button class="btn btn-outline" id="btnUnmatch" style="flex:1;" aria-label="Unmatch">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
              Unmatch
            </button>
            <button class="btn btn-outline" id="btnBlock" style="flex:1;" aria-label="Block or report">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
              Block
            </button>
          </div>
        </div>
      </div>
    `,(L=document.getElementById("btnMessage"))==null||L.addEventListener("click",()=>{b("Messaging coming soon!","info")}),(k=document.getElementById("btnUnmatch"))==null||k.addEventListener("click",async()=>{if(confirm("Unmatch? You won't see each other again."))try{await y.matches.unmatch(e),b("Unmatched"),f.navigate("matches")}catch(u){b(u.message,"error")}}),(E=document.getElementById("btnBlock"))==null||E.addEventListener("click",async()=>{const u=prompt("Why are you blocking? (optional)");try{await y.block.block({blocked_user_id:s.id,reason:u||""}),b("User blocked"),f.navigate("matches")}catch(l){b(l.message,"error")}})}i()}const Oe=["music","movies","books","tv_shows","podcasts","games","food","travel","hobbies","values"];function ze(e){const t=new Date(e),o=new Date-t,a=Math.floor(o/864e5);return a===0?"today":a===1?"yesterday":a<7?`${a} days ago`:t.toLocaleDateString()}function q(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function Fe(){const e=I.user;return e?`
    <div class="screen active" id="profileScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">My Profile</h1>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-body" style="text-align:center; padding-top:32px; padding-bottom:24px;">
            <div class="avatar avatar-xl" style="margin:0 auto 16px;">${O(e.first_name.charAt(0).toUpperCase())}</div>
            <h2 style="font-size:var(--text-2xl); font-weight:700;">${O(e.first_name)}</h2>
            <div style="color:var(--color-text-muted); margin-top:4px;">${e.age||""} · ${e.city||""} · ${e.gender||""}</div>
            <div style="margin-top:12px; display:flex; gap:8px; justify-content:center; flex-wrap:wrap;">
              <span class="chip">${e.email||""}</span>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">About</h3>
          </div>
          <div class="card-body">
            <div class="profile-field">
              <span class="profile-field-label">Bio</span>
              <span class="profile-field-value" id="profileBio">Loading...</span>
            </div>
            <div class="profile-field">
              <span class="profile-field-label">Member since</span>
              <span class="profile-field-value" id="memberSince">Loading...</span>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Taste Profile</h3>
            <button class="btn btn-secondary" id="btnEditTastes" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="tasteCategories"></div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Emotional Profile</h3>
            <button class="btn btn-secondary" id="btnEditEmotional" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="emotionalProfile"></div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header" style="display:flex; align-items:center; justify-content:space-between;">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Preferences</h3>
            <button class="btn btn-secondary" id="btnEditPreferences" style="font-size:var(--text-sm);">Edit</button>
          </div>
          <div class="card-body" id="preferences"></div>
        </div>

        <div class="card">
          <div class="card-body">
            <button class="btn btn-danger btn-block" id="btnDeleteAccount">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"></path><line x1="10" y1="11" x2="10" y2="17"></line><line x1="14" y1="11" x2="14" y2="17"></line></svg>
              Delete Account
            </button>
          </div>
        </div>
      </div>
    </div>
  `:(f.navigate("welcome"),"")}async function Ue(){var t,i,o,a,s,n;const e=I.user;if(e){try{const[c,p,m]=await Promise.all([y.profile.get().catch(()=>null),y.emotional.get().catch(()=>null),y.preferences.get().catch(()=>null)]);document.getElementById("profileBio").textContent=(c==null?void 0:c.bio)||"No bio yet",document.getElementById("memberSince").textContent=e.created_at?new Date(e.created_at).toLocaleDateString():"Unknown";const v=document.getElementById("tasteCategories");if(c){const k=[{key:"music",label:"Music"},{key:"movies",label:"Movies"},{key:"books",label:"Books"},{key:"tv_shows",label:"TV Shows"},{key:"podcasts",label:"Podcasts"},{key:"games",label:"Games"},{key:"food",label:"Food & Drink"},{key:"travel",label:"Travel"},{key:"hobbies",label:"Hobbies"},{key:"values",label:"Values"}];v.innerHTML=k.map(E=>{var l;const u=((l=c[E.key])==null?void 0:l.items)||[];return u.length?`
          <div style="margin-bottom:16px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">${E.label}</div>
            <div style="display:flex; flex-wrap:wrap; gap:6px;">
              ${u.slice(0,10).map(r=>`<span class="chip">${O(r)}</span>`).join("")}
              ${u.length>10?`<span class="chip" style="color:var(--color-text-subtle);">+${u.length-10} more</span>`:""}
            </div>
          </div>
        `:""}).join("")}else v.innerHTML='<p style="color:var(--color-text-muted);">No taste profile yet</p>';const w=document.getElementById("emotionalProfile");if(p){let k=`<p style="font-size:var(--text-sm); color:var(--color-text-muted); margin-bottom:12px;">Your emotional profile is <strong>private</strong> and never shown to anyone. It's used only for compatibility simulation.</p>`;(t=p.easy_situations)!=null&&t.length&&(k+=`<div style="margin-bottom:12px;"><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Easy situations (${p.easy_situations.length})</div><div style="display:flex; flex-wrap:wrap; gap:6px;">${p.easy_situations.slice(0,5).map(E=>`<span class="chip chip-success">${O(E)}</span>`).join("")}</div></div>`),(i=p.hard_situations)!=null&&i.length&&(k+=`<div><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Hard situations (${p.hard_situations.length})</div><div style="display:flex; flex-direction:column; gap:6px;">${p.hard_situations.slice(0,3).map(E=>`<span class="chip">${O(E.situation)} — ${E.trait_rating}/5</span>`).join("")}</div></div>`),w.innerHTML=k}else w.innerHTML='<p style="color:var(--color-text-muted);">No emotional profile yet (optional)</p>';const L=document.getElementById("preferences");m?L.innerHTML=`
        <div class="profile-field"><span class="profile-field-label">Age range</span><span class="profile-field-value">${m.min_age} – ${m.max_age}</span></div>
        <div class="profile-field"><span class="profile-field-label">Genders of interest</span><span class="profile-field-value">${(m.genders_of_interest||[]).join(", ")}</span></div>
        <div class="profile-field"><span class="profile-field-label">Cities</span><span class="profile-field-value">${(m.cities_of_interest||[]).join(", ")||"All"}</span></div>
        <div class="profile-field"><span class="profile-field-label">Max distance</span><span class="profile-field-value">${m.max_distance_km?m.max_distance_km+" km":"Any"}</span></div>
      `:L.innerHTML='<p style="color:var(--color-text-muted);">No preferences set</p>'}catch{b("Failed to load profile","error")}(o=document.getElementById("btnEditTastes"))==null||o.addEventListener("click",()=>f.navigate("onboarding")),(a=document.getElementById("btnEditEmotional"))==null||a.addEventListener("click",()=>f.navigate("onboarding")),(s=document.getElementById("btnEditPreferences"))==null||s.addEventListener("click",()=>f.navigate("settings")),(n=document.getElementById("btnDeleteAccount"))==null||n.addEventListener("click",async()=>{if(!(prompt('Type "DELETE" to confirm account deletion:')!=="DELETE"||!confirm("This will permanently delete your account, profile, matches, and all data. Continue?")))try{await y.auth.deleteMe(),I.clearUser(),localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),b("Account deleted"),f.navigate("welcome")}catch(m){b(m.message,"error")}})}}function O(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function Re(){const e=I.user;return e?`
    <div class="screen active" id="settingsScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">Settings</h1>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Account</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Email</span>
                <span class="settings-item-desc" id="settingsEmail">${e.email}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Name</span>
                <span class="settings-item-desc" id="settingsName">${e.first_name}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">City</span>
                <span class="settings-item-desc" id="settingsCity">${e.city||"Not set"}</span>
              </div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Gender</span>
                <span class="settings-item-desc" id="settingsGender">${e.gender||"Not set"}</span>
              </div>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Matching Preferences</h3>
          </div>
          <div class="card-body">
            <form id="preferencesForm">
              <div class="input-group">
                <label class="input-label">Age Range</label>
                <div style="display:flex; gap:12px;">
                  <div class="input-group" style="margin-bottom:0; flex:1;">
                    <label class="input-label" style="font-size:11px; margin-bottom:4px;">Min</label>
                    <input type="number" id="prefMinAge" min="18" max="99" value="18" style="width:100%;">
                  </div>
                  <div class="input-group" style="margin-bottom:0; flex:1;">
                    <label class="input-label" style="font-size:11px; margin-bottom:4px;">Max</label>
                    <input type="number" id="prefMaxAge" min="18" max="99" value="99" style="width:100%;">
                  </div>
                </div>
              </div>
              <div class="input-group">
                <label class="input-label">Genders of Interest</label>
                <div style="display:flex; flex-wrap:wrap; gap:8px;">
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="woman" checked> Women</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="man" checked> Men</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="nonbinary" checked> Non-binary</label>
                  <label style="display:flex; align-items:center; gap:6px; cursor:pointer;"><input type="checkbox" name="genders" value="everyone"> Everyone</label>
                </div>
              </div>
              <div class="input-group">
                <label class="input-label">Cities (optional, comma-separated)</label>
                <input type="text" id="prefCities" placeholder="New York, San Francisco, Austin" style="width:100%;">
                <p class="input-hint">Leave empty for all cities</p>
              </div>
              <div class="input-group">
                <label class="input-label">Max Distance (km, optional)</label>
                <input type="number" id="prefMaxDistance" min="1" max="1000" placeholder="50" style="width:100%;">
              </div>
              <button type="submit" class="btn btn-primary btn-block" style="margin-top:8px;">Save Preferences</button>
            </form>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Notifications</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">New Matches</span>
                <span class="settings-item-desc">Get notified when you match with someone</span>
              </div>
              <div class="toggle active" id="toggleMatches" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Messages</span>
                <span class="settings-item-desc">Get notified when you receive a message</span>
              </div>
              <div class="toggle active" id="toggleMessages" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Super Likes</span>
                <span class="settings-item-desc">Get notified when someone Super Likes you</span>
              </div>
              <div class="toggle" id="toggleSuperLikes" role="switch" aria-checked="false" tabindex="0"></div>
            </div>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Privacy & Safety</h3>
          </div>
          <div class="card-body">
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Show me on Frequency</span>
                <span class="settings-item-desc">Your profile appears in others' feeds</span>
              </div>
              <div class="toggle active" id="toggleDiscoverable" role="switch" aria-checked="true" tabindex="0"></div>
            </div>
            <div class="settings-item">
              <div class="settings-item-info">
                <span class="settings-item-title">Show distance</span>
                <span class="settings-item-desc">Show approximate distance to other users</span>
              </div>
              <div class="toggle" id="toggleDistance" role="switch" aria-checked="false" tabindex="0"></div>
            </div>
            <button class="btn btn-secondary btn-block" id="btnBlockedUsers" style="margin-top:8px; text-align:left; justify-content:flex-start;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="12" cy="12" r="10"/><line x1="4.93" y1="4.93" x2="19.07" y2="19.07"/></svg>
              Blocked Users
            </button>
          </div>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-header">
            <h3 style="font-size:var(--text-lg); font-weight:600;">Data & Privacy</h3>
          </div>
          <div class="card-body">
            <button class="btn btn-secondary btn-block" id="btnExportData" style="text-align:left; justify-content:flex-start; margin-bottom:8px;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"></path><polyline points="7 10 12 15 17 10"></polyline><line x1="12" y1="15" x2="12" y2="3"></line></svg>
              Export My Data
            </button>
            <button class="btn btn-secondary btn-block" id="btnPrivacyPolicy" style="text-align:left; justify-content:flex-start;">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"></path></svg>
              Privacy Policy
            </button>
          </div>
        </div>

        <div class="card">
          <div class="card-body">
            <button class="btn btn-danger btn-block" id="btnLogout">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"></path><polyline points="16 17 21 12 16 7"></polyline><line x1="21" y1="12" x2="9" y2="12"></line></svg>
              Log Out
            </button>
          </div>
        </div>
      </div>
    </div>
  `:(f.navigate("welcome"),"")}async function We(){var t,i,o,a,s;if(I.user){try{const n=await y.preferences.get();n&&(document.getElementById("prefMinAge").value=n.min_age,document.getElementById("prefMaxAge").value=n.max_age,document.getElementById("prefCities").value=(n.cities_of_interest||[]).join(", "),document.getElementById("prefMaxDistance").value=n.max_distance_km||"",document.querySelectorAll('input[name="genders"]').forEach(c=>{var p;c.checked=((p=n.genders_of_interest)==null?void 0:p.includes(c.value))||!1}))}catch{}(t=document.getElementById("preferencesForm"))==null||t.addEventListener("submit",async n=>{n.preventDefault();const c=n.target.querySelector('button[type="submit"]');c.disabled=!0,c.textContent="Saving...";try{const p=Array.from(document.querySelectorAll('input[name="genders"]:checked')).map(v=>v.value),m=document.getElementById("prefCities").value.split(",").map(v=>v.trim()).filter(Boolean);await y.preferences.update({min_age:parseInt(document.getElementById("prefMinAge").value),max_age:parseInt(document.getElementById("prefMaxAge").value),genders_of_interest:p,cities_of_interest:m,max_distance_km:document.getElementById("prefMaxDistance").value?parseInt(document.getElementById("prefMaxDistance").value):null}),b("Preferences saved")}catch(p){b(p.message,"error")}finally{c.disabled=!1,c.textContent="Save Preferences"}}),document.querySelectorAll(".toggle").forEach(n=>{n.addEventListener("click",()=>{n.classList.toggle("active"),n.setAttribute("aria-checked",n.classList.contains("active"))}),n.addEventListener("keydown",c=>{(c.key==="Enter"||c.key===" ")&&(c.preventDefault(),n.click())})}),(i=document.getElementById("btnBlockedUsers"))==null||i.addEventListener("click",async()=>{try{const c=(await y.block.list()).blocks||[];if(c.length===0){b("No blocked users");return}const p=c.map(m=>{var v;return`${((v=m.blocked_user)==null?void 0:v.first_name)||"Unknown"} (${m.reason||"No reason"})`}).join(`
`);alert(`Blocked users:
`+p)}catch(n){b(n.message,"error")}}),(o=document.getElementById("btnExportData"))==null||o.addEventListener("click",async()=>{try{const[n,c,p,m,v]=await Promise.all([y.profile.get().catch(()=>null),y.emotional.get().catch(()=>null),y.preferences.get().catch(()=>null),y.matches.list().catch(()=>({matches:[]})),y.block.list().catch(()=>({blocks:[]}))]),w={profile:n,emotional:c,preferences:p,matches:m.matches,blocks:v.blocks},L=new Blob([JSON.stringify(w,null,2)],{type:"application/json"}),k=URL.createObjectURL(L),E=document.createElement("a");E.href=k,E.download=`frequency-data-${Date.now()}.json`,E.click(),URL.revokeObjectURL(k),b("Data exported")}catch(n){b(n.message,"error")}}),(a=document.getElementById("btnPrivacyPolicy"))==null||a.addEventListener("click",()=>{window.open("/privacy.html","_blank")}),(s=document.getElementById("btnLogout"))==null||s.addEventListener("click",async()=>{if(confirm("Log out?")){try{await y.auth.logout()}catch{}I.clearUser(),localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),f.navigate("welcome")}})}}const Y={welcome:Se,signup:Le,onboarding:Ie,swipe:Pe,matches:qe,matchDetail:Ne,profile:Fe,settings:Re},Qe={welcome:Be,signup:$e,onboarding:Me,swipe:He,matches:De,matchDetail:je,profile:Ue,settings:We};let U=null;async function Ve(e,t){if(["onboarding","swipe","matches","matchDetail","profile","settings"].includes(e)&&!t)return await Y.welcome();const a=await(Y[e]||Y.welcome)();return U&&typeof U.cleanup=="function"&&U.cleanup(),setTimeout(()=>{const s=Qe[e];s&&(U=s()||{})},0),a}async function Je(){document.body.innerHTML=`
    <div class="app" id="app">
      <header class="header" id="header" role="banner">
        <div class="header-title" id="headerTitle">Frequency</div>
        <div class="header-actions" id="headerActions"></div>
      </header>
      <main id="main" role="main"></main>
      <nav class="tab-bar" id="tabBar" role="navigation" aria-label="Main navigation">
        <button class="tab-btn" data-screen="swipe" aria-label="Swipe">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>
          <span>Swipe</span>
        </button>
        <button class="tab-btn" data-screen="matches" aria-label="Matches">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20.84 4.61a5.5 5.5 0 0 0-7.78 0L12 5.67l-1.06-1.06a5.5 5.5 0 0 0-7.78 7.78l1.06 1.06L12 21.23l7.78-7.78 1.06-1.06a5.5 5.5 0 0 0 0-7.78z"></path></svg>
          <span>Matches</span>
        </button>
        <button class="tab-btn" data-screen="profile" aria-label="Profile">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"></path><circle cx="12" cy="7" r="4"></circle></svg>
          <span>Profile</span>
        </button>
      </nav>
      <div class="toast" id="toast" role="alert" aria-live="polite"></div>
      <div class="modal-overlay" id="modalOverlay" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
        <div class="modal" id="modal">
          <div class="modal-header">
            <h3 class="modal-title" id="modalTitle"></h3>
            <button class="modal-close" id="modalClose" aria-label="Close">
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg>
            </button>
          </div>
          <div class="modal-body" id="modalBody"></div>
          <div class="modal-footer" id="modalFooter"></div>
        </div>
      </div>
    </div>
  `,document.getElementById("app");const e=document.getElementById("main"),t=document.getElementById("header"),i=document.getElementById("headerTitle"),o=document.getElementById("headerActions"),a=document.getElementById("tabBar"),s=document.getElementById("toast"),n=document.getElementById("modalOverlay"),c=document.getElementById("modalTitle"),p=document.getElementById("modalBody"),m=document.getElementById("modalFooter"),v=document.getElementById("modalClose");window.showToast=(u,l="success")=>b(s,u,l),window.showModal=(u,l,r="")=>{c.textContent=u,p.innerHTML=l,m.innerHTML=r,n.classList.add("show"),document.body.style.overflow="hidden"},window.hideModal=()=>{n.classList.remove("show"),document.body.style.overflow=""},v.addEventListener("click",hideModal),n.addEventListener("click",u=>{u.target===n&&hideModal()}),document.addEventListener("keydown",u=>{u.key==="Escape"&&hideModal()}),I.onAuthChange(async u=>{w(u),L(u),await f.navigate(f.currentRoute||(u?"swipe":"welcome"))});function w(u){var l;u?(t.style.display="flex",i.textContent="Frequency",o.innerHTML=`
        <button class="icon-btn" id="btnSettings" aria-label="Settings">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
        </button>
      `,(l=document.getElementById("btnSettings"))==null||l.addEventListener("click",()=>f.navigate("settings"))):t.style.display="none"}function L(u){u?(a.style.display="flex",document.querySelectorAll(".tab-btn").forEach(l=>{l.addEventListener("click",()=>f.navigate(l.dataset.screen))})):a.style.display="none"}async function k(){const u=f.currentScreen,l=I.user;e.innerHTML=await Ve(u,l),E(u)}function E(u){document.querySelectorAll(".tab-btn").forEach(l=>{l.classList.toggle("active",l.dataset.screen===u),l.setAttribute("aria-selected",l.dataset.screen===u)})}f.onNavigate=k,await f.init(),Ee()}document.addEventListener("DOMContentLoaded",Je);;window.__frequencyInit=Je;if(document.readyState!=="loading"){Je().catch(e=>console.error(e))}
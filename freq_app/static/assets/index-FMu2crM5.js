(function(){const t=document.createElement("link").relList;if(t&&t.supports&&t.supports("modulepreload"))return;for(const a of document.querySelectorAll('link[rel="modulepreload"]'))o(a);new MutationObserver(a=>{for(const s of a)if(s.type==="childList")for(const n of s.addedNodes)n.tagName==="LINK"&&n.rel==="modulepreload"&&o(n)}).observe(document,{childList:!0,subtree:!0});function i(a){const s={};return a.integrity&&(s.integrity=a.integrity),a.referrerPolicy&&(s.referrerPolicy=a.referrerPolicy),a.crossOrigin==="use-credentials"?s.credentials="include":a.crossOrigin==="anonymous"?s.credentials="omit":s.credentials="same-origin",s}function o(a){if(a.ep)return;a.ep=!0;const s=i(a);fetch(a.href,s)}})();const API_BASE="";async function request(e,t={}){const i={"Content-Type":"application/json",...t.headers},o=localStorage.getItem("access_token");o&&(i.Authorization=`Bearer ${o}`);const a=await fetch(`${API_BASE}${e}`,{...t,headers:i,credentials:"include"});if(a.status===401){if(await refreshToken())return i.Authorization=`Bearer ${localStorage.getItem("access_token")}`,fetch(`${API_BASE}${e}`,{...t,headers:i,credentials:"include"});throw localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),window.location.href="/#welcome",new Error("Unauthorized")}if(!a.ok){const s=await a.json().catch(()=>({detail:"Request failed"}));throw new Error(s.detail||`HTTP ${a.status}`)}return a.status===204?null:a.json()}async function refreshToken(){const e=localStorage.getItem("refresh_token");if(!e)return!1;try{const t=await fetch(`${API_BASE}/auth/refresh`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh_token:e})});if(!t.ok)return!1;const i=await t.json();return localStorage.setItem("access_token",i.access_token),!0}catch{return!1}}const api={auth:{signup:e=>request("/auth/signup",{method:"POST",body:JSON.stringify(e)}),login:e=>request("/auth/login",{method:"POST",body:JSON.stringify(e)}),me:()=>request("/auth/me"),logout:()=>request("/auth/logout",{method:"POST"}),deleteMe:()=>request("/auth/me",{method:"DELETE"})},profile:{get:()=>request("/profile"),create:e=>request("/profile",{method:"POST",body:JSON.stringify(e)}),update:e=>request("/profile",{method:"PATCH",body:JSON.stringify(e)}),delete:()=>request("/profile",{method:"DELETE"}),getWithScore:e=>request(`/profile/${e}`)},emotional:{get:()=>request("/emotional"),create:e=>request("/emotional",{method:"POST",body:JSON.stringify(e)}),update:e=>request("/emotional",{method:"PATCH",body:JSON.stringify(e)}),delete:()=>request("/emotional",{method:"DELETE"})},preferences:{get:()=>request("/preferences"),create:e=>request("/preferences",{method:"POST",body:JSON.stringify(e)}),update:e=>request("/preferences",{method:"PATCH",body:JSON.stringify(e)})},feed:{get:(e={})=>{const t=new URLSearchParams(e).toString();return request(`/feed${t?"?"+t:""}`)},preview:e=>request(`/feed/${e}/preview`)},swipe:{swipe:e=>request("/swipe",{method:"POST",body:JSON.stringify(e)}),history:(e={})=>request(`/swipe/history?${new URLSearchParams(e)}`)},matches:{list:()=>request("/matches"),unmatch:e=>request("/matches/unmatch",{method:"POST",body:JSON.stringify({match_id:e})}),get:e=>request(`/matches/${e}`)},block:{block:e=>request("/block",{method:"POST",body:JSON.stringify(e)}),unblock:e=>request(`/block/${e}`,{method:"DELETE"}),list:()=>request("/block")},report:{report:e=>request("/report",{method:"POST",body:JSON.stringify(e)})},seed:(e=30)=>request("/api/seed",{method:"POST",body:JSON.stringify({count:e})})},routes={welcome:{auth:!1},signup:{auth:!1},onboarding:{auth:!0},swipe:{auth:!0},matches:{auth:!0},matchDetail:{auth:!0,param:"matchId"},profile:{auth:!0},settings:{auth:!0}};let currentRoute=null,currentScreen=null,routeParams={},onNavigateCallback=null;function parseHash(){const e=window.location.hash.slice(1)||"welcome",[t,i]=e.split("?"),o={};return i&&new URLSearchParams(i).forEach((a,s)=>o[s]=a),{path:t,params:o}}function matchRoute(e){for(const[t,i]of Object.entries(routes))if(i.param){const o=t.replace(i.param,"([^/]+)"),a=new RegExp(`^${o}$`),s=e.match(a);if(s)return{name:t,config:i,paramValue:s[1]}}else if(e===t)return{name:t,config:i,paramValue:null};return{name:"welcome",config:routes.welcome,paramValue:null}}async function navigate(e,t={}){const{name:i,config:o,paramValue:a}=matchRoute(e);if(o.auth&&!localStorage.getItem("access_token")){window.location.hash="#welcome";return}currentRoute=e,currentScreen=i,routeParams={...t},a&&(routeParams[Object.keys(routes[i]||{})[0]||"id"]=a),window.location.hash=`#${e}${Object.keys(t).length?"?"+new URLSearchParams(t).toString():""}`,onNavigateCallback&&await onNavigateCallback()}function init$1(){console.log("router.init() called"),window.addEventListener("hashchange",async()=>{console.log("hashchange event fired");const{path:s,params:n}=parseHash(),{name:l,config:u,paramValue:p}=matchRoute(s);if(u.auth&&!localStorage.getItem("access_token")){window.location.hash="#welcome";return}currentRoute=s,currentScreen=l,routeParams={...n},p&&(routeParams[Object.keys(routes[l]||{})[0]||"id"]=p),onNavigateCallback&&await onNavigateCallback()});const{path:e,params:t}=parseHash();console.log("Initial parseHash:",{path:e,params:t});const{name:i,config:o,paramValue:a}=matchRoute(e);currentRoute=e,currentScreen=i,routeParams={...t},a&&(routeParams[Object.keys(routes[i]||{})[0]||"id"]=a),console.log("onNavigateCallback:",onNavigateCallback?"set":"NOT SET"),onNavigateCallback?(console.log("Calling onNavigateCallback"),onNavigateCallback()):console.log("onNavigateCallback not set, initial render skipped")}const router={get currentRoute(){return currentRoute},get currentScreen(){return currentScreen},get params(){return routeParams},navigate,init:init$1,set onNavigate(e){onNavigateCallback=e},get onNavigate(){return onNavigateCallback}},listeners=new Set;let user=null;function notify(){listeners.forEach(e=>e(user))}const store={get user(){return user},setUser(e){user=e,e?localStorage.setItem("user",JSON.stringify(e)):localStorage.removeItem("user"),notify()},async loadUser(){const e=localStorage.getItem("user");if(e)try{return user=JSON.parse(e),notify(),user}catch{localStorage.removeItem("user")}return null},clearUser(){user=null,localStorage.removeItem("user"),notify()},onAuthChange(e){return listeners.add(e),user&&e(user),()=>listeners.delete(e)}};function registerSW(){if("serviceWorker"in navigator){let o=function(){if(document.getElementById("installPrompt"))return;const s=document.createElement("button");s.id="installPrompt",s.className="btn btn-primary",s.style.position="fixed",s.style.bottom="calc(var(--tab-bar-height) + var(--safe-bottom) + 16px)",s.style.left="50%",s.style.transform="translateX(-50%)",s.style.zIndex="500",s.textContent="Install Frequency",s.addEventListener("click",async()=>{if(i){i.prompt();const{outcome:n}=await i.userChoice;n==="accepted"&&console.log("User accepted install"),i=null,a()}}),document.body.appendChild(s)},a=function(){const s=document.getElementById("installPrompt");s&&s.remove()};var e=o,t=a;window.addEventListener("load",async()=>{try{const s=await navigator.serviceWorker.register("/sw.js");console.log("Service Worker registered:",s.scope),s.addEventListener("updatefound",()=>{const n=s.installing;n.addEventListener("statechange",()=>{n.state==="installed"&&navigator.serviceWorker.controller&&confirm("A new version of Frequency is available. Reload to update?")&&window.location.reload()})})}catch(s){console.log("Service Worker registration failed:",s)}});let i;window.addEventListener("beforeinstallprompt",s=>{s.preventDefault(),i=s,o()}),window.addEventListener("appinstalled",()=>{console.log("PWA installed"),a(),i=null})}}function showToast(e,t,i="success"){e.textContent="",e.className=`toast show ${i}`;const o=document.createElementNS("http://www.w3.org/2000/svg","svg");o.setAttribute("class","toast-icon"),o.setAttribute("viewBox","0 0 24 24"),o.setAttribute("fill","none"),o.setAttribute("stroke","currentColor"),o.setAttribute("stroke-width","2"),o.setAttribute("stroke-linecap","round"),o.setAttribute("stroke-linejoin","round"),i==="success"?o.innerHTML='<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>':i==="error"?o.innerHTML='<circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>':o.innerHTML='<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>';const a=document.createElement("span");a.textContent=t,e.appendChild(o),e.appendChild(a),setTimeout(()=>{e.classList.remove("show")},4e3)}async function renderWelcome(){return`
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
  `}async function renderSignup(){return`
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
  `}function bindWelcomeEvents(){const e=document.getElementById("loginForm"),t=document.getElementById("btnSignup");e&&e.addEventListener("submit",async i=>{i.preventDefault();const o=new FormData(e),a=Object.fromEntries(o),s=e.querySelector('button[type="submit"]');s.disabled=!0,s.textContent="Signing in...";try{const n=await api.auth.login(a);localStorage.setItem("access_token",n.access_token),localStorage.setItem("refresh_token",n.refresh_token||""),store.setUser({id:n.user_id,first_name:n.first_name}),showToast("Welcome back!"),router.navigate("onboarding")}catch(n){showToast(n.message,"error")}finally{s.disabled=!1,s.textContent="Sign In"}}),t&&t.addEventListener("click",()=>router.navigate("signup"))}function bindSignupEvents(){const e=document.getElementById("signupForm"),t=document.getElementById("linkLogin"),i=document.getElementById("dob");if(i){const o=new Date,a=new Date(o.getFullYear()-18,o.getMonth(),o.getDate());i.max=a.toISOString().split("T")[0]}e&&e.addEventListener("submit",async o=>{o.preventDefault();const a=new FormData(e),s=Object.fromEntries(a),n=e.querySelector('button[type="submit"]');n.disabled=!0,n.textContent="Creating account...";try{const l=await api.auth.signup(s);localStorage.setItem("access_token",l.access_token),localStorage.setItem("refresh_token",l.refresh_token||""),store.setUser({id:l.user_id,first_name:l.first_name}),showToast("Account created! Let's set up your profile."),router.navigate("onboarding")}catch(l){showToast(l.message,"error")}finally{n.disabled=!1,n.textContent="Create Account"}}),t&&t.addEventListener("click",o=>{o.preventDefault(),router.navigate("welcome")})}const TASTE_CATEGORIES=[{key:"music",label:"Music",hint:"Artists, genres, albums, songs"},{key:"movies",label:"Movies",hint:"Films, directors, franchises"},{key:"books",label:"Books",hint:"Authors, series, genres"},{key:"tv_shows",label:"TV Shows",hint:"Series, streaming shows"},{key:"podcasts",label:"Podcasts",hint:"Shows, hosts, topics"},{key:"games",label:"Games",hint:"Video games, board games"},{key:"food",label:"Food & Drink",hint:"Cuisines, dishes, restaurants"},{key:"travel",label:"Travel",hint:"Destinations, trip styles"},{key:"hobbies",label:"Hobbies",hint:"Activities, crafts, interests"},{key:"values",label:"Values",hint:"What matters to you"}],WEIGHT_OPTIONS=[{value:1,label:"Nice to have"},{value:2,label:"Somewhat important"},{value:3,label:"Important"},{value:4,label:"Very important"},{value:5,label:"Essential"}];let onboardingData={about:{first_name:"",bio:""},photos:[],tastes:{},emotional:{easy_situations:[],hard_situations:[]}},currentStep=0;const steps=["about","photos","tastes","emotional"];async function renderOnboarding(){onboardingData={about:{first_name:"",bio:""},photos:[],tastes:{},emotional:{easy_situations:[],hard_situations:[]}},currentStep=0;const e=store.user;e!=null&&e.first_name&&(onboardingData.about.first_name=e.first_name);try{const t=await api.profile.get();t&&TASTE_CATEGORIES.forEach(i=>{var o,a;(a=(o=t[i.key])==null?void 0:o.items)!=null&&a.length&&(onboardingData.tastes[i.key]=t[i.key].items.map((s,n)=>{var l,u;return{name:s,weight:((u=(l=t[i.key])==null?void 0:l.weights)==null?void 0:u[s])||3}}))})}catch{}try{const t=await api.emotional.get();t&&(onboardingData.emotional.easy_situations=t.easy_situations||[],onboardingData.emotional.hard_situations=t.hard_situations||[])}catch{}return`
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
              <input type="text" id="firstName" name="first_name" value="${escapeHtml$4(onboardingData.about.first_name)}" maxlength="50" required autocomplete="given-name">
            </div>
            <div class="input-group">
              <label class="input-label" for="bio">Short Bio</label>
              <textarea id="bio" name="bio" rows="4" placeholder="A few words about yourself..." maxlength="300" autocomplete="off">${escapeHtml$4(onboardingData.about.bio)}</textarea>
              <p class="input-hint"><span id="bioCount">${onboardingData.about.bio.length}</span>/300 characters</p>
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
            ${TASTE_CATEGORIES.map((t,i)=>`
              <div class="taste-category" data-category="${t.key}">
                <div class="taste-category-header">
                  <span class="taste-category-title">${t.label}</span>
                  <span class="taste-category-hint">${t.hint}</span>
                </div>
                <div class="taste-tags" id="tags-${t.key}" data-category="${t.key}" role="list" aria-label="${t.label} items">
                  ${(onboardingData.tastes[t.key]||[]).map((o,a)=>`
                    <span class="taste-tag selected" data-name="${escapeHtml$4(o.name)}" data-weight="${o.weight}" role="listitem">
                      ${escapeHtml$4(o.name)}
                      <span class="taste-tag-remove" data-category="${t.key}" data-name="${escapeHtml$4(o.name)}" aria-label="Remove ${escapeHtml$4(o.name)}">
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
                    ${WEIGHT_OPTIONS.map(o=>`<option value="${o.value}" ${o.value===3?"selected":""}>${o.label}</option>`).join("")}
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
              ${onboardingData.emotional.easy_situations.map(t=>`
                <span class="taste-tag selected" data-name="${escapeHtml$4(t)}" role="listitem">${escapeHtml$4(t)}<span class="taste-tag-remove" data-type="easy" data-name="${escapeHtml$4(t)}" aria-label="Remove ${escapeHtml$4(t)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span></span>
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
              ${onboardingData.emotional.hard_situations.map((t,i)=>`
                <div class="hard-situation" data-index="${i}">
                  <div class="hard-situation-header">
                    <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" value="${escapeHtml$4(t.situation)}" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
                    <button type="button" class="hard-situation-remove" data-index="${i}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
                  </div>
                  <div class="hard-situation-row">
                    <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
                      <input type="number" class="hard-trait-input" min="1" max="5" value="${t.trait_rating}" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
                    </div>
                    <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
                      <input type="text" class="hard-helps-input" value="${escapeHtml$4(t.what_helps)}" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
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
  `}function bindOnboardingEvents(){const e=document.querySelectorAll(".onboarding-step"),t=document.querySelectorAll(".onboarding-progress-step"),i=document.getElementById("btnBack"),o=document.getElementById("btnNext"),a=document.getElementById("bio"),s=document.getElementById("bioCount");function n(d){currentStep=d,e.forEach((r,c)=>{r.classList.toggle("active",c===d),r.hidden=c!==d}),t.forEach((r,c)=>{r.classList.toggle("active",c===d),r.classList.toggle("complete",c<d)}),i.style.display=d===0?"none":"inline-flex",o.textContent=d===steps.length-1?"Finish":"Next",document.querySelector(".onboarding-progress").setAttribute("aria-valuenow",d+1)}function l(d){const r=steps[d];r==="about"?(onboardingData.about.first_name=document.getElementById("firstName").value.trim(),onboardingData.about.bio=document.getElementById("bio").value.trim()):r==="tastes"?document.querySelectorAll(".taste-tag.selected").forEach(c=>{const m=c.dataset.category;onboardingData.tastes[m]||(onboardingData.tastes[m]=[]),onboardingData.tastes[m].find(k=>k.name===c.dataset.name)||onboardingData.tastes[m].push({name:c.dataset.name,weight:parseInt(c.dataset.weight)})}):r==="emotional"&&(onboardingData.emotional.easy_situations=Array.from(document.querySelectorAll("#easyTags .taste-tag.selected")).map(c=>c.dataset.name),onboardingData.emotional.hard_situations=[],document.querySelectorAll(".hard-situation").forEach(c=>{const m=c.querySelector(".hard-situation-input").value.trim(),y=parseInt(c.querySelector(".hard-trait-input").value)||3,k=c.querySelector(".hard-helps-input").value.trim();m&&onboardingData.emotional.hard_situations.push({situation:m,trait_rating:y,what_helps:k})}))}async function u(d){return d===0&&!document.getElementById("firstName").value.trim()?(showToast("Please enter your name","error"),!1):!0}o.addEventListener("click",async()=>{await u(currentStep)&&(l(currentStep),currentStep<steps.length-1?n(currentStep+1):await saveOnboarding())}),i.addEventListener("click",()=>{l(currentStep),currentStep>0&&n(currentStep-1)}),a&&s&&a.addEventListener("input",()=>s.textContent=a.value.length);const p=document.getElementById("addPhotoBtn"),g=document.getElementById("photoInput"),v=document.getElementById("photoGrid");p==null||p.addEventListener("click",()=>g==null?void 0:g.click()),g==null||g.addEventListener("change",d=>{Array.from(d.target.files).forEach(r=>{if(r.type.startsWith("image/")){const c=new FileReader;c.onload=m=>{const y=document.createElement("div");y.className="photo-slot",y.innerHTML=`<img src="${m.target.result}" alt="Profile photo"><button type="button" class="photo-remove" aria-label="Remove photo"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>`,y.querySelector(".photo-remove").addEventListener("click",()=>y.remove()),v.insertBefore(y,p)},c.readAsDataURL(r)}}),g.value=""}),document.querySelectorAll(".taste-input-field").forEach(d=>{d.addEventListener("keydown",r=>{if(r.key==="Enter"){r.preventDefault();const c=d.dataset.category,m=document.querySelector(`.weight-select[data-category="${c}"]`).value,y=d.value.trim();if(!y)return;addTasteTag(c,y,m),d.value=""}})}),document.querySelectorAll(".taste-tag-remove[data-category]").forEach(d=>{d.addEventListener("click",()=>{var m;const r=d.dataset.category,c=d.dataset.name;(m=document.querySelector(`.taste-tag[data-category="${r}"][data-name="${c}"]`))==null||m.remove()})});const w=document.getElementById("easyInput");w==null||w.addEventListener("keydown",d=>{if(d.key==="Enter"){d.preventDefault();const r=w.value.trim();if(!r)return;addEasyTag(r),w.value=""}}),document.querySelectorAll('.taste-tag-remove[data-type="easy"]').forEach(d=>{d.addEventListener("click",()=>{var r;(r=document.querySelector(`.taste-tag[data-name="${d.dataset.name}"]`))==null||r.remove()})});const f=document.getElementById("addHardBtn"),b=document.getElementById("hardSituations");let h=document.querySelectorAll(".hard-situation").length;f==null||f.addEventListener("click",()=>{const d=document.createElement("div");d.className="hard-situation",d.dataset.index=h,d.innerHTML=`
      <div class="hard-situation-header">
        <input type="text" class="hard-situation-input input-group" style="margin-bottom:0; flex:1;" placeholder="Situation (e.g., Large parties)" aria-label="Hard situation">
        <button type="button" class="hard-situation-remove" data-index="${h}" aria-label="Remove this situation"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></button>
      </div>
      <div class="hard-situation-row">
        <div class="taste-input input-group" style="margin-bottom:0; flex:1;">
          <input type="number" class="hard-trait-input" min="1" max="5" value="3" placeholder="How hard (1–5)" aria-label="How hard (1-5)">
        </div>
        <div class="taste-input input-group" style="margin-bottom:0; flex:2;">
          <input type="text" class="hard-helps-input" placeholder="What helps (e.g., Having a quiet corner)" aria-label="What helps">
        </div>
      </div>
    `,b.appendChild(d),d.querySelector(".hard-situation-remove").addEventListener("click",()=>d.remove()),h++}),document.querySelectorAll(".hard-situation-remove").forEach(d=>{d.addEventListener("click",()=>{var r;return(r=d.closest(".hard-situation"))==null?void 0:r.remove()})}),n(0)}function addTasteTag(e,t,i){const o=document.getElementById(`tags-${e}`);if(o.querySelector(`[data-name="${escapeHtml$4(t)}"]`))return;const a=document.createElement("span");a.className="taste-tag selected",a.dataset.category=e,a.dataset.name=t,a.dataset.weight=i,a.innerHTML=`${escapeHtml$4(t)}<span class="taste-tag-remove" data-category="${e}" data-name="${escapeHtml$4(t)}" aria-label="Remove ${escapeHtml$4(t)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`,o.appendChild(a),a.querySelector(".taste-tag-remove").addEventListener("click",()=>a.remove())}function addEasyTag(e){const t=document.getElementById("easyTags");if(t.querySelector(`[data-name="${escapeHtml$4(e)}"]`))return;const i=document.createElement("span");i.className="taste-tag selected",i.dataset.name=e,i.innerHTML=`${escapeHtml$4(e)}<span class="taste-tag-remove" data-type="easy" data-name="${escapeHtml$4(e)}" aria-label="Remove ${escapeHtml$4(e)}"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><line x1="18" y1="6" x2="6" y2="18"></line><line x1="6" y1="6" x2="18" y2="18"></line></svg></span>`,t.appendChild(i),i.querySelector(".taste-tag-remove").addEventListener("click",()=>i.remove())}async function saveOnboarding(){const e=document.getElementById("btnNext");e.disabled=!0,e.textContent="Saving...";try{await api.profile.create({...onboardingData.about});for(const[t,i]of Object.entries(onboardingData.tastes)){const o={[t]:{items:i.map(a=>a.name),weights:Object.fromEntries(i.map(a=>[a.name,a.weight]))}};await api.profile.update(o)}(onboardingData.emotional.easy_situations.length||onboardingData.emotional.hard_situations.length)&&await api.emotional.create(onboardingData.emotional),await api.preferences.create({min_age:18,max_age:99,genders_of_interest:["everyone"]}),showToast("Profile saved! Finding your matches..."),router.navigate("swipe")}catch(t){showToast(t.message,"error")}finally{e.disabled=!1,e.textContent="Finish"}}function escapeHtml$4(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}let currentCandidate=null,isSwiping=!1,startX=0,currentX=0,startTime=0;async function renderSwipe(){return`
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
  `}function bindSwipeEvents(){const e=document.getElementById("cardContainer"),t=document.getElementById("emptyState"),i=document.getElementById("loading"),o=document.getElementById("swipeActions"),a=document.getElementById("btnLeft"),s=document.getElementById("btnRight"),n=document.getElementById("btnSuper"),l=document.getElementById("btnSeed");document.getElementById("keyboardHint");const u=document.getElementById("superLikeTooltip");function p(r){i.style.display=r?"flex":"none",e.style.display=r?"none":"block",o.style.display=r?"none":"flex",t.style.display="none"}function g(){a.disabled=!1,s.disabled=!1,n.disabled=!1}function v(){a.disabled=!0,s.disabled=!0,n.disabled=!0}async function w(){var r;p(!0);try{const c=await api.feed.get({limit:1});p(!1),((r=c.items)==null?void 0:r.length)>0?(f(c.items[0]),t.style.display="none"):(e.innerHTML="",t.style.display="flex",o.style.display="none")}catch{p(!1),showToast("Failed to load feed","error"),t.style.display="flex"}}function f(r){var $,L,B,T,_,I,C,M,A,H,D,q,P,N,O,j,R;currentCandidate=r;const c=r.user,m=r.profile;r.is_provisional;const y=r.simulation_score??r.taste_score;r.match_reasons;const k=(((L=($=m.music)==null?void 0:$.items)==null?void 0:L.slice(0,3))||[]).concat(((T=(B=m.movies)==null?void 0:B.items)==null?void 0:T.slice(0,2))||[]).concat(((I=(_=m.games)==null?void 0:_.items)==null?void 0:I.slice(0,2))||[]).concat(((M=(C=m.books)==null?void 0:C.items)==null?void 0:M.slice(0,2))||[]).filter(Boolean).slice(0,6).map(z=>`<span class="chip chip-primary">${escapeHtml$3(z)}</span>`).join(""),x=[`What's your favorite ${((H=(A=m.music)==null?void 0:A.items)==null?void 0:H[0])||"song"} lately?`,`I see you like ${((q=(D=m.movies)==null?void 0:D.items)==null?void 0:q[0])||((N=(P=m.games)==null?void 0:P.items)==null?void 0:N[0])||"that"} — what got you into it?`,`Best ${((j=(O=m.travel)==null?void 0:O.items)==null?void 0:j[0])||"trip"} you've ever taken?`,"If you could master any skill instantly, what would it be?","What's a small thing that made your day recently?"],E=x[Math.floor(Math.random()*x.length)],S=((R=c.first_name)==null?void 0:R.charAt(0).toUpperCase())||"?";e.innerHTML=`
      <div class="swipe-card" id="swipeCard" role="button" tabindex="0" aria-label="${escapeHtml$3(c.first_name)}, ${c.age}, ${Math.round(y)}% match">
        <div class="swipe-card-image" style="background: linear-gradient(135deg, var(--color-accent-light) 0%, var(--color-bg-muted) 100%); display:flex; align-items:center; justify-content:center; color:var(--color-text-muted); font-size:64px; font-weight:700;">${S}</div>
        <div class="swipe-card-content">
          <div class="swipe-card-header">
            <div>
              <h2 class="swipe-card-name">${escapeHtml$3(c.first_name)}<span class="swipe-card-age">${c.age}</span></h2>
              <div style="font-size:var(--text-sm); color:var(--color-text-muted); margin-top:4px;">${escapeHtml$3(c.city)} · ${escapeHtml$3(c.gender)}</div>
            </div>
            <span class="swipe-card-match">${Math.round(y)}% match</span>
          </div>
          ${m.bio?`<p class="swipe-card-bio">${escapeHtml$3(m.bio)}</p>`:""}
          ${k?`<div class="swipe-card-chips">${k}</div>`:""}
          <div class="swipe-card-starter">💬 ${escapeHtml$3(E)}</div>
        </div>
      </div>
    `,g(),b()}function b(){const r=document.getElementById("swipeCard");if(!r)return;let c=!1;const m=x=>{isSwiping||(c=!0,startX=x,currentX=0,startTime=Date.now(),r.style.transition="none",r.style.willChange="transform")},y=x=>{if(!c||isSwiping)return;currentX=x-startX;const E=window.innerWidth*.4,S=Math.max(-E,Math.min(E,currentX)),$=S/E*25;r.style.transform=`translateX(${S}px) rotate(${$}deg)`,Math.abs(S)>60&&(r.style.boxShadow=S>0?"0 12px 40px rgba(16, 185, 129, 0.3)":"0 12px 40px rgba(239, 68, 68, 0.3)")},k=()=>{if(!c||isSwiping)return;c=!1,r.style.transition="transform 0.3s cubic-bezier(0.16, 1, 0.3, 1)",r.style.willChange="auto";const x=window.innerWidth*.25,E=Math.abs(currentX)/(Date.now()-startTime);if((Math.abs(currentX)>x||E>.5)&&Math.abs(currentX)>60){const $=currentX>0?"right":"left";h($)}else r.style.transform="",r.style.boxShadow=""};r.addEventListener("mousedown",x=>m(x.clientX)),r.addEventListener("touchstart",x=>m(x.touches[0].clientX),{passive:!0}),window.addEventListener("mousemove",x=>y(x.clientX)),window.addEventListener("touchmove",x=>y(x.touches[0].clientX),{passive:!0}),window.addEventListener("mouseup",k),window.addEventListener("touchend",k)}function h(r){isSwiping=!0,v();const c=document.getElementById("swipeCard");c&&(c.classList.add(`swiping-${r}`),setTimeout(()=>{d(r)},250))}async function d(r){var c,m;if(currentCandidate)try{const y=await api.swipe.swipe({swiped_user_id:currentCandidate.user.id,direction:r});y.is_match?(showToast(`🎉 It's a match with ${((m=(c=y.match)==null?void 0:c.other_user)==null?void 0:m.first_name)||"someone"}!`,"success"),setTimeout(()=>router.navigate("matches"),1500)):w()}catch(y){showToast(y.message,"error");const k=document.getElementById("swipeCard");k&&(k.classList.remove(`swiping-${r}`),k.style.transform="",k.style.boxShadow=""),g(),isSwiping=!1}}a==null||a.addEventListener("click",()=>h("left")),s==null||s.addEventListener("click",()=>h("right")),n==null||n.addEventListener("click",()=>h("super")),l==null||l.addEventListener("click",async()=>{l.disabled=!0,l.textContent="Adding...";try{await api.seed(30),showToast("Added demo users!"),w()}catch(r){showToast(r.message,"error")}finally{l.disabled=!1,l.textContent="Add Demo Users"}}),n==null||n.addEventListener("mouseenter",()=>u.classList.add("show")),n==null||n.addEventListener("mouseleave",()=>u.classList.remove("show")),n==null||n.addEventListener("touchstart",()=>u.classList.add("show"),{passive:!0}),n==null||n.addEventListener("touchend",()=>setTimeout(()=>u.classList.remove("show"),2e3)),document.addEventListener("keydown",r=>{router.currentScreen==="swipe"&&(r.target.tagName==="INPUT"||r.target.tagName==="TEXTAREA"||isSwiping||(r.key==="ArrowLeft"?h("left"):r.key==="ArrowRight"?h("right"):r.key==="ArrowUp"&&h("super")))}),w()}function escapeHtml$3(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function renderMatches(){return`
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
  `}async function bindMatchesEvents(){const e=document.getElementById("matchesContainer"),t=document.getElementById("emptyState");async function i(){var o,a,s,n,l,u;try{const g=(await api.matches.list()).matches||[];if(g.length===0){e.innerHTML="",t.style.display="flex";return}t.style.display="none",e.innerHTML=g.map(v=>`
        <a href="#matchDetail?matchId=${v.id}" class="match-item" data-match-id="${v.id}">
          <div class="match-item-avatar">
            <div class="avatar">${escapeHtml$2(v.other_user.first_name.charAt(0).toUpperCase())}</div>
            <span class="match-item-badge">${Math.round(v.compatibility_score)}%</span>
          </div>
          <div class="match-item-info">
            <div class="match-item-name">${escapeHtml$2(v.other_user.first_name)}</div>
            <div class="match-item-meta">
              <span class="match-item-score">${v.other_user.age} · ${escapeHtml$2(v.other_user.city)}</span>
              <span class="match-item-score">${Math.round(v.compatibility_score)}% match</span>
            </div>
            <div class="match-item-chips" id="chips-${v.id}"></div>
          </div>
        </a>
      `).join("");for(const v of g)try{const f=(await api.feed.preview(v.other_user.id)).profile,b=(((a=(o=f.music)==null?void 0:o.items)==null?void 0:a.slice(0,2))||[]).concat(((n=(s=f.movies)==null?void 0:s.items)==null?void 0:n.slice(0,1))||[]).concat(((u=(l=f.games)==null?void 0:l.items)==null?void 0:u.slice(0,1))||[]).filter(Boolean).slice(0,4).map(h=>`<span class="chip match-item-chip">${escapeHtml$2(h)}</span>`).join("");document.getElementById(`chips-${v.id}`).innerHTML=b}catch{}}catch{showToast("Failed to load matches","error")}}i()}function escapeHtml$2(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function renderMatchDetail(){return router.params.matchId?`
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
  `:(router.navigate("matches"),"")}async function bindMatchDetailEvents(){const e=router.params.matchId,t=document.getElementById("matchDetailContent");if(!e){router.navigate("matches");return}async function i(){var a;try{const s=await api.matches.get(e);o(s)}catch(s){t.innerHTML=`
        <div class="empty-state">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
          <h3>Could not load match</h3>
          <p>${s.message}</p>
          <button class="btn btn-primary" id="btnBackMatches" style="margin-top:16px; width:auto;">Back to Matches</button>
        </div>
      `,(a=document.getElementById("btnBackMatches"))==null||a.addEventListener("click",()=>router.navigate("matches"))}}function o(a){var w,f,b;const s=a.user,n=a.profile,l=a.simulation_score??a.taste_score,u=a.simulation_score===void 0||a.simulation_score===null,p=[];TASTE_KEYS.forEach(h=>{var r;(((r=n[h])==null?void 0:r.items)||[]).forEach(c=>{p.includes(c)||p.push(c)})});const g=p.slice(0,8).map(h=>`<span class="chip chip-primary">${escapeHtml$1(h)}</span>`).join(""),v="What's something you've been really into lately?";t.innerHTML=`
      <div class="card">
        <div class="card-header">
          <div style="display:flex; align-items:center; gap:16px;">
            <div class="avatar avatar-xl">${escapeHtml$1(s.first_name.charAt(0).toUpperCase())}</div>
            <div>
              <h2 style="font-size:var(--text-2xl); font-weight:700;">${escapeHtml$1(s.first_name)}<span style="font-weight:500; color:var(--color-text-muted); margin-left:8px;">${s.age}</span></h2>
              <div style="color:var(--color-text-muted); margin-top:4px;">${escapeHtml$1(s.city)} · ${escapeHtml$1(s.gender)}</div>
            </div>
          </div>
        </div>
        <div class="card-body">
          <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:16px; padding-bottom:16px; border-bottom:1px solid var(--color-border);">
            <span class="badge badge-match">${Math.round(l)}% ${u?"(taste)":"match"}</span>
            <span style="font-size:var(--text-sm); color:var(--color-text-muted);">Matched ${formatDate(a.matched_at)}</span>
          </div>

          ${n.bio?`<p style="margin-bottom:20px; line-height:var(--leading-relaxed);">${escapeHtml$1(n.bio)}</p>`:""}

          ${g?`
            <div style="margin-bottom:20px;">
              <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:12px; text-transform:uppercase; letter-spacing:0.5px;">Shared interests</div>
              <div style="display:flex; flex-wrap:wrap; gap:8px;">${g}</div>
            </div>
          `:""}

          <div style="padding:16px; background:var(--color-bg-muted); border:1px solid var(--color-border); border-radius:var(--radius-md); margin-bottom:20px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Conversation starter</div>
            <p style="font-size:var(--text-base); color:var(--color-text);">"${escapeHtml$1(v)}"</p>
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
    `,(w=document.getElementById("btnMessage"))==null||w.addEventListener("click",()=>{showToast("Messaging coming soon!","info")}),(f=document.getElementById("btnUnmatch"))==null||f.addEventListener("click",async()=>{if(confirm("Unmatch? You won't see each other again."))try{await api.matches.unmatch(e),showToast("Unmatched"),router.navigate("matches")}catch(h){showToast(h.message,"error")}}),(b=document.getElementById("btnBlock"))==null||b.addEventListener("click",async()=>{const h=prompt("Why are you blocking? (optional)");try{await api.block.block({blocked_user_id:s.id,reason:h||""}),showToast("User blocked"),router.navigate("matches")}catch(d){showToast(d.message,"error")}})}i()}const TASTE_KEYS=["music","movies","books","tv_shows","podcasts","games","food","travel","hobbies","values"];function formatDate(e){const t=new Date(e),o=new Date-t,a=Math.floor(o/864e5);return a===0?"today":a===1?"yesterday":a<7?`${a} days ago`:t.toLocaleDateString()}function escapeHtml$1(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function renderProfile(){const e=store.user;return e?`
    <div class="screen active" id="profileScreen">
      <div class="page">
        <div class="page-header">
          <h1 class="page-title">My Profile</h1>
        </div>

        <div class="card" style="margin-bottom:24px;">
          <div class="card-body" style="text-align:center; padding-top:32px; padding-bottom:24px;">
            <div class="avatar avatar-xl" style="margin:0 auto 16px;">${escapeHtml(e.first_name.charAt(0).toUpperCase())}</div>
            <h2 style="font-size:var(--text-2xl); font-weight:700;">${escapeHtml(e.first_name)}</h2>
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
  `:(router.navigate("welcome"),"")}async function bindProfileEvents(){var t,i,o,a,s,n;const e=store.user;if(e){try{const[l,u,p]=await Promise.all([api.profile.get().catch(()=>null),api.emotional.get().catch(()=>null),api.preferences.get().catch(()=>null)]);document.getElementById("profileBio").textContent=(l==null?void 0:l.bio)||"No bio yet",document.getElementById("memberSince").textContent=e.created_at?new Date(e.created_at).toLocaleDateString():"Unknown";const g=document.getElementById("tasteCategories");if(l){const f=[{key:"music",label:"Music"},{key:"movies",label:"Movies"},{key:"books",label:"Books"},{key:"tv_shows",label:"TV Shows"},{key:"podcasts",label:"Podcasts"},{key:"games",label:"Games"},{key:"food",label:"Food & Drink"},{key:"travel",label:"Travel"},{key:"hobbies",label:"Hobbies"},{key:"values",label:"Values"}];g.innerHTML=f.map(b=>{var d;const h=((d=l[b.key])==null?void 0:d.items)||[];return h.length?`
          <div style="margin-bottom:16px;">
            <div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">${b.label}</div>
            <div style="display:flex; flex-wrap:wrap; gap:6px;">
              ${h.slice(0,10).map(r=>`<span class="chip">${escapeHtml(r)}</span>`).join("")}
              ${h.length>10?`<span class="chip" style="color:var(--color-text-subtle);">+${h.length-10} more</span>`:""}
            </div>
          </div>
        `:""}).join("")}else g.innerHTML='<p style="color:var(--color-text-muted);">No taste profile yet</p>';const v=document.getElementById("emotionalProfile");if(u){let f=`<p style="font-size:var(--text-sm); color:var(--color-text-muted); margin-bottom:12px;">Your emotional profile is <strong>private</strong> and never shown to anyone. It's used only for compatibility simulation.</p>`;(t=u.easy_situations)!=null&&t.length&&(f+=`<div style="margin-bottom:12px;"><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Easy situations (${u.easy_situations.length})</div><div style="display:flex; flex-wrap:wrap; gap:6px;">${u.easy_situations.slice(0,5).map(b=>`<span class="chip chip-success">${escapeHtml(b)}</span>`).join("")}</div></div>`),(i=u.hard_situations)!=null&&i.length&&(f+=`<div><div style="font-size:var(--text-sm); font-weight:600; color:var(--color-text-muted); margin-bottom:8px; text-transform:uppercase; letter-spacing:0.5px;">Hard situations (${u.hard_situations.length})</div><div style="display:flex; flex-direction:column; gap:6px;">${u.hard_situations.slice(0,3).map(b=>`<span class="chip">${escapeHtml(b.situation)} — ${b.trait_rating}/5</span>`).join("")}</div></div>`),v.innerHTML=f}else v.innerHTML='<p style="color:var(--color-text-muted);">No emotional profile yet (optional)</p>';const w=document.getElementById("preferences");p?w.innerHTML=`
        <div class="profile-field"><span class="profile-field-label">Age range</span><span class="profile-field-value">${p.min_age} – ${p.max_age}</span></div>
        <div class="profile-field"><span class="profile-field-label">Genders of interest</span><span class="profile-field-value">${(p.genders_of_interest||[]).join(", ")}</span></div>
        <div class="profile-field"><span class="profile-field-label">Cities</span><span class="profile-field-value">${(p.cities_of_interest||[]).join(", ")||"All"}</span></div>
        <div class="profile-field"><span class="profile-field-label">Max distance</span><span class="profile-field-value">${p.max_distance_km?p.max_distance_km+" km":"Any"}</span></div>
      `:w.innerHTML='<p style="color:var(--color-text-muted);">No preferences set</p>'}catch{showToast("Failed to load profile","error")}(o=document.getElementById("btnEditTastes"))==null||o.addEventListener("click",()=>router.navigate("onboarding")),(a=document.getElementById("btnEditEmotional"))==null||a.addEventListener("click",()=>router.navigate("onboarding")),(s=document.getElementById("btnEditPreferences"))==null||s.addEventListener("click",()=>router.navigate("settings")),(n=document.getElementById("btnDeleteAccount"))==null||n.addEventListener("click",async()=>{if(!(prompt('Type "DELETE" to confirm account deletion:')!=="DELETE"||!confirm("This will permanently delete your account, profile, matches, and all data. Continue?")))try{await api.auth.deleteMe(),store.clearUser(),localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),showToast("Account deleted"),router.navigate("welcome")}catch(p){showToast(p.message,"error")}})}}function escapeHtml(e){const t=document.createElement("div");return t.textContent=e,t.innerHTML}async function renderSettings(){const e=store.user;return e?`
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
  `:(router.navigate("welcome"),"")}async function bindSettingsEvents(){var t,i,o,a,s;if(store.user){try{const n=await api.preferences.get();n&&(document.getElementById("prefMinAge").value=n.min_age,document.getElementById("prefMaxAge").value=n.max_age,document.getElementById("prefCities").value=(n.cities_of_interest||[]).join(", "),document.getElementById("prefMaxDistance").value=n.max_distance_km||"",document.querySelectorAll('input[name="genders"]').forEach(l=>{var u;l.checked=((u=n.genders_of_interest)==null?void 0:u.includes(l.value))||!1}))}catch{}(t=document.getElementById("preferencesForm"))==null||t.addEventListener("submit",async n=>{n.preventDefault();const l=n.target.querySelector('button[type="submit"]');l.disabled=!0,l.textContent="Saving...";try{const u=Array.from(document.querySelectorAll('input[name="genders"]:checked')).map(g=>g.value),p=document.getElementById("prefCities").value.split(",").map(g=>g.trim()).filter(Boolean);await api.preferences.update({min_age:parseInt(document.getElementById("prefMinAge").value),max_age:parseInt(document.getElementById("prefMaxAge").value),genders_of_interest:u,cities_of_interest:p,max_distance_km:document.getElementById("prefMaxDistance").value?parseInt(document.getElementById("prefMaxDistance").value):null}),showToast("Preferences saved")}catch(u){showToast(u.message,"error")}finally{l.disabled=!1,l.textContent="Save Preferences"}}),document.querySelectorAll(".toggle").forEach(n=>{n.addEventListener("click",()=>{n.classList.toggle("active"),n.setAttribute("aria-checked",n.classList.contains("active"))}),n.addEventListener("keydown",l=>{(l.key==="Enter"||l.key===" ")&&(l.preventDefault(),n.click())})}),(i=document.getElementById("btnBlockedUsers"))==null||i.addEventListener("click",async()=>{try{const l=(await api.block.list()).blocks||[];if(l.length===0){showToast("No blocked users");return}const u=l.map(p=>{var g;return`${((g=p.blocked_user)==null?void 0:g.first_name)||"Unknown"} (${p.reason||"No reason"})`}).join(`
`);alert(`Blocked users:
`+u)}catch(n){showToast(n.message,"error")}}),(o=document.getElementById("btnExportData"))==null||o.addEventListener("click",async()=>{try{const[n,l,u,p,g]=await Promise.all([api.profile.get().catch(()=>null),api.emotional.get().catch(()=>null),api.preferences.get().catch(()=>null),api.matches.list().catch(()=>({matches:[]})),api.block.list().catch(()=>({blocks:[]}))]),v={profile:n,emotional:l,preferences:u,matches:p.matches,blocks:g.blocks},w=new Blob([JSON.stringify(v,null,2)],{type:"application/json"}),f=URL.createObjectURL(w),b=document.createElement("a");b.href=f,b.download=`frequency-data-${Date.now()}.json`,b.click(),URL.revokeObjectURL(f),showToast("Data exported")}catch(n){showToast(n.message,"error")}}),(a=document.getElementById("btnPrivacyPolicy"))==null||a.addEventListener("click",()=>{window.open("/privacy.html","_blank")}),(s=document.getElementById("btnLogout"))==null||s.addEventListener("click",async()=>{if(confirm("Log out?")){try{await api.auth.logout()}catch{}store.clearUser(),localStorage.removeItem("access_token"),localStorage.removeItem("refresh_token"),router.navigate("welcome")}})}}const screenRenderers={welcome:renderWelcome,signup:renderSignup,onboarding:renderOnboarding,swipe:renderSwipe,matches:renderMatches,matchDetail:renderMatchDetail,profile:renderProfile,settings:renderSettings},screenBindings={welcome:bindWelcomeEvents,signup:bindSignupEvents,onboarding:bindOnboardingEvents,swipe:bindSwipeEvents,matches:bindMatchesEvents,matchDetail:bindMatchDetailEvents,profile:bindProfileEvents,settings:bindSettingsEvents};let currentBindings=null;async function renderScreen(e,t){if(["onboarding","swipe","matches","matchDetail","profile","settings"].includes(e)&&!t)return await screenRenderers.welcome();const a=await(screenRenderers[e]||screenRenderers.welcome)();return currentBindings&&typeof currentBindings.cleanup=="function"&&currentBindings.cleanup(),setTimeout(()=>{const s=screenBindings[e];s&&(currentBindings=s()||{})},0),a}async function init(){eval("console.log('main.js init() CALLED')"),eval("console.log('document.readyState:', document.readyState)"),window.moduleErrors=[],window.addEventListener("error",e=>{console.log("WINDOW ERROR:",e.message),window.moduleErrors.push(e.message)}),window.addEventListener("unhandledrejection",e=>{console.log("UNHANDLED REJECTION:",e.reason),window.moduleErrors.push(String(e.reason))}),console.log("main.js init() called"),console.log("document.body:",document.body),console.log("document.body.innerHTML length before:",document.body.innerHTML.length),document.body.innerHTML=`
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
  `,console.log("document.body.innerHTML length after:",document.body.innerHTML.length);const app=document.getElementById("app");console.log("app element:",app);const main=document.getElementById("main");console.log("main element:",main);const header=document.getElementById("header"),headerTitle=document.getElementById("headerTitle"),headerActions=document.getElementById("headerActions"),tabBar=document.getElementById("tabBar"),toastEl=document.getElementById("toast"),modalOverlay=document.getElementById("modalOverlay"),modalTitle=document.getElementById("modalTitle"),modalBody=document.getElementById("modalBody"),modalFooter=document.getElementById("modalFooter"),modalClose=document.getElementById("modalClose");window.showToast=(e,t="success")=>showToast(toastEl,e,t),window.showModal=(e,t,i="")=>{modalTitle.textContent=e,modalBody.innerHTML=t,modalFooter.innerHTML=i,modalOverlay.classList.add("show"),document.body.style.overflow="hidden"},window.hideModal=()=>{modalOverlay.classList.remove("show"),document.body.style.overflow=""},modalClose.addEventListener("click",hideModal),modalOverlay.addEventListener("click",e=>{e.target===modalOverlay&&hideModal()}),document.addEventListener("keydown",e=>{e.key==="Escape"&&hideModal()}),store.onAuthChange(async e=>{updateHeader(e),updateTabBar(e),await router.navigate(router.currentRoute||(e?"swipe":"welcome"))});function updateHeader(e){var t;e?(header.style.display="flex",headerTitle.textContent="Frequency",headerActions.innerHTML=`
        <button class="icon-btn" id="btnSettings" aria-label="Settings">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
        </button>
      `,(t=document.getElementById("btnSettings"))==null||t.addEventListener("click",()=>router.navigate("settings"))):header.style.display="none"}function updateTabBar(e){e?(tabBar.style.display="flex",document.querySelectorAll(".tab-btn").forEach(t=>{t.addEventListener("click",()=>router.navigate(t.dataset.screen))})):tabBar.style.display="none"}async function renderCurrentScreen(){const e=router.currentScreen,t=store.user;main.innerHTML=await renderScreen(e,t),setActiveTab(e)}function setActiveTab(e){document.querySelectorAll(".tab-btn").forEach(t=>{t.classList.toggle("active",t.dataset.screen===e),t.setAttribute("aria-selected",t.dataset.screen===e)})}router.onNavigate=renderCurrentScreen,eval("console.log('router.onNavigate set, calling router.init()')"),await router.init(),eval("console.log('router.init() completed')"),registerSW()}window.__frequencyInit=init,document.readyState!=="loading"&&init().catch(e=>console.error("init failed:",e));

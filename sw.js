/* 페이스노트 — 오프라인 캐시 Service Worker
   정적 파일만 캐시합니다. 운동·식단 기록은 localStorage에만 있고 여기를 거치지 않습니다. */
'use strict';

var CACHE_VERSION = 'pacenote-v1.0.0';
var CACHE_NAME = CACHE_VERSION;

var PRECACHE = [
  './',
  './index.html',
  './manifest.json',
  './privacy.html',
  './icons/icon-192.png',
  './icons/icon-512.png'
];

self.addEventListener('install', function(event){
  event.waitUntil(
    caches.open(CACHE_NAME).then(function(cache){
      /* 한 파일이 없어도 설치는 성공시킨다 */
      return Promise.all(PRECACHE.map(function(url){
        return cache.add(new Request(url, { cache: 'reload' })).catch(function(){ return null; });
      }));
    }).then(function(){
      return self.skipWaiting();
    })
  );
});

self.addEventListener('activate', function(event){
  event.waitUntil(
    caches.keys().then(function(keys){
      return Promise.all(keys.map(function(key){
        if(key !== CACHE_NAME){ return caches.delete(key); }
        return null;
      }));
    }).then(function(){
      return self.clients.claim();
    })
  );
});

self.addEventListener('fetch', function(event){
  var req = event.request;
  if(req.method !== 'GET'){ return; }

  var url = new URL(req.url);
  if(url.origin !== self.location.origin){ return; }

  /* 페이지 이동은 네트워크 우선(앱 업데이트가 즉시 반영되도록), 실패하면 캐시 */
  if(req.mode === 'navigate'){
    event.respondWith(
      fetch(req).then(function(res){
        var copy = res.clone();
        caches.open(CACHE_NAME).then(function(cache){ cache.put('./index.html', copy); }).catch(function(){});
        return res;
      }).catch(function(){
        return caches.match('./index.html').then(function(hit){
          return hit || caches.match('./');
        });
      })
    );
    return;
  }

  event.respondWith(
    caches.match(req).then(function(hit){
      if(hit){ return hit; }
      return fetch(req).then(function(res){
        if(res && res.status === 200 && res.type === 'basic'){
          var copy = res.clone();
          caches.open(CACHE_NAME).then(function(cache){ cache.put(req, copy); }).catch(function(){});
        }
        return res;
      }).catch(function(){
        return caches.match('./index.html');
      });
    })
  );
});

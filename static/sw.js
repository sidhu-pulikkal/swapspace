/* Minimal, CSRF-safe SWAPSPACE service worker for offline shell and Web Push alerts.
   Dynamic HTML pages and POST forms always bypass cache so login sessions and
   CSRF tokens never go stale; push payloads open exact internal paths in the app. */

const OFFLINE_CACHE = "swapspace-offline-v2";
const OFFLINE_URL = "/offline";

self.addEventListener("install", function (event) {
  event.waitUntil(
    caches.open(OFFLINE_CACHE).then(function (cache) {
      return cache.add(OFFLINE_URL);
    })
  );
  self.skipWaiting();
});

self.addEventListener("activate", function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(
        keys
          .filter(function (key) {
            return key !== OFFLINE_CACHE;
          })
          .map(function (key) {
            return caches.delete(key);
          })
      );
    }).then(function () {
      return self.clients.claim();
    })
  );
});

self.addEventListener("fetch", function (event) {
  if (event.request.mode !== "navigate") {
    return;
  }

  event.respondWith(
    fetch(event.request).catch(function () {
      return caches.match(OFFLINE_URL);
    })
  );
});

function sanitizeNotificationPath(rawPath) {
  if (typeof rawPath === "string" && rawPath.indexOf("/") === 0 && rawPath.indexOf("//") !== 0) {
    return rawPath;
  }
  return "/borrow/notifications";
}

self.addEventListener("push", function (event) {
  var payload = {
    title: "SWAPSPACE",
    body: "You have a new update on SWAPSPACE.",
    url: "/borrow/notifications",
    tag: "swapspace-alert-general",
    icon: "/static/icons/icon-192.png",
    badge: "/static/icons/logo-light.png"
  };

  if (event.data) {
    try {
      var parsed = event.data.json();
      if (parsed && typeof parsed === "object") {
        if (parsed.title) payload.title = String(parsed.title);
        if (parsed.body) payload.body = String(parsed.body);
        if (parsed.url) payload.url = sanitizeNotificationPath(String(parsed.url));
        if (parsed.tag) payload.tag = String(parsed.tag);
        if (parsed.icon) payload.icon = String(parsed.icon);
        if (parsed.badge) payload.badge = String(parsed.badge);
      }
    } catch (_jsonErr) {
      var fallbackText = event.data.text();
      if (fallbackText) {
        payload.body = fallbackText;
      }
    }
  }

  event.waitUntil(
    self.registration.showNotification(payload.title, {
      body: payload.body,
      icon: payload.icon,
      badge: payload.badge,
      tag: payload.tag,
      renotify: true,
      data: { url: payload.url }
    })
  );
});

self.addEventListener("notificationclick", function (event) {
  event.notification.close();
  var targetPath = sanitizeNotificationPath(
    event.notification.data && event.notification.data.url
  );
  var targetUrl = new URL(targetPath, self.location.origin).href;

  event.waitUntil(
    self.clients.matchAll({ type: "window", includeUncontrolled: true }).then(function (windowClients) {
      for (var i = 0; i < windowClients.length; i += 1) {
        var client = windowClients[i];
        if (client.url.indexOf(self.location.origin) === 0 && "focus" in client) {
          if (typeof client.navigate === "function" && client.url !== targetUrl) {
            return client.navigate(targetUrl).then(function (navigated) {
              return navigated ? navigated.focus() : client.focus();
            }).catch(function () {
              return client.focus();
            });
          }
          return client.focus();
        }
      }
      if (self.clients.openWindow) {
        return self.clients.openWindow(targetUrl);
      }
      return null;
    })
  );
});

/* Paddle.js v2: initialize on the default payment link (/) and open overlay checkout from US/UK Subscribe. */
(function () {
  "use strict";
  var button = document.querySelector("[data-paddle-price]");
  var boot = document.getElementById("paddle-boot");
  var token =
    (button && button.getAttribute("data-paddle-token")) ||
    (boot && boot.getAttribute("data-paddle-token")) ||
    "";
  var defaultSuccess = "https://caegis.club/payment-thanks";
  var ready = false;

  // The Caegis Club partner code from a partner link (main.js / caegis.club/r/CODE), passed to checkout so a
  // subscription bought here is credited to that partner.
  function partnerCode() {
    var m = document.cookie.match(/(?:^|;\s*)cg_ref=([A-Z0-9]{4,20})(?:;|$)/);
    return m ? m[1] : "";
  }

  function successUrl() {
    return (button && button.getAttribute("data-paddle-success")) || defaultSuccess;
  }

  function init() {
    if (ready) return true;
    if (!window.Paddle || !token) return false;
    window.Paddle.Initialize({
      token: token,
      eventCallback: function (ev) {
        if (ev && ev.name === "checkout.completed") {
          window.location.href = successUrl();
        }
      },
    });
    ready = true;
    return true;
  }

  function whenPaddleReady(fn) {
    if (window.Paddle) {
      fn();
      return;
    }
    var n = 0;
    var t = setInterval(function () {
      n += 1;
      if (window.Paddle || n > 80) {
        clearInterval(t);
        if (window.Paddle) fn();
      }
    }, 50);
  }

  whenPaddleReady(function () {
    init();
  });

  if (button) {
    button.addEventListener("click", function () {
      if (!init()) return;
      var priceId = button.getAttribute("data-paddle-price") || "";
      if (!priceId) return;
      window.Paddle.Checkout.open({
        items: [{ priceId: priceId, quantity: 1 }],
        settings: { displayMode: "overlay", theme: "light", successUrl: successUrl() },
        customData: partnerCode() ? { source: "caegis-site-pricing", ref: partnerCode() } : { source: "caegis-site-pricing" },
      });
    });
  }
})();

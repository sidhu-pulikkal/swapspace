/* Plain JavaScript for SWAPSPACE UI controls (no external libraries). */

document.addEventListener("DOMContentLoaded", function () {
  // 1. Accessible mobile navigation menu toggle.
  var navToggle = document.getElementById("nav-toggle");
  var primaryNav = document.getElementById("primary-nav");

  if (navToggle && primaryNav) {
    var openIcon = navToggle.querySelector(".nav-toggle__icon-open");
    var closeIcon = navToggle.querySelector(".nav-toggle__icon-close");

    function setMenuOpen(isOpen) {
      primaryNav.classList.toggle("is-open", isOpen);
      navToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
      if (openIcon && closeIcon) {
        openIcon.hidden = isOpen;
        closeIcon.hidden = !isOpen;
      }
    }

    navToggle.addEventListener("click", function () {
      var currentlyOpen = navToggle.getAttribute("aria-expanded") === "true";
      setMenuOpen(!currentlyOpen);
    });

    // Close the mobile menu when pressing Escape.
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && primaryNav.classList.contains("is-open")) {
        setMenuOpen(false);
        navToggle.focus();
      }
    });

    // Close the mobile menu when a link inside it is activated on small/tablet screens.
    primaryNav.addEventListener("click", function (event) {
      if (event.target.closest("a") && window.innerWidth < 1024) {
        setMenuOpen(false);
      }
    });

    // Reset menu state when resizing to desktop width.
    window.addEventListener("resize", function () {
      if (window.innerWidth >= 1024 && primaryNav.classList.contains("is-open")) {
        setMenuOpen(false);
      }
    });
  }

  // 2. Allow dismissing flash messages cleanly.
  document.addEventListener("click", function (event) {
    var closeButton = event.target.closest("[data-dismiss-flash]");
    if (!closeButton) {
      return;
    }
    var flashItem = closeButton.closest(".flash");
    if (flashItem) {
      flashItem.remove();
    }
  });

  // 3. Phone requirement popup (+91 + exact 10 digits) + safe double-submit guard.
  var phoneModal = document.getElementById("phone-required-modal");
  var openPhoneModal = null;

  function trapModalTab(dialogEl, event) {
    if (event.key !== "Tab" || !dialogEl) {
      return;
    }
    var focusables = Array.prototype.slice.call(
      dialogEl.querySelectorAll('a[href], button:not([disabled]), input:not([disabled])')
    );
    if (!focusables.length) {
      return;
    }
    var firstEl = focusables[0];
    var lastEl = focusables[focusables.length - 1];
    if (event.shiftKey && (document.activeElement === firstEl || document.activeElement === dialogEl)) {
      event.preventDefault();
      lastEl.focus();
    } else if (!event.shiftKey && document.activeElement === lastEl) {
      event.preventDefault();
      firstEl.focus();
    }
  }

  if (phoneModal) {
    var phoneDialog = phoneModal.querySelector(".apk-modal__dialog");
    var phoneForm = phoneModal.querySelector("[data-phone-popup-form]");
    var phoneDigitsInput = document.getElementById("phone-popup-digits");
    var phoneFieldWrap = document.getElementById("phone-popup-field-wrap");
    var phoneErrorEl = document.getElementById("phone-popup-error");
    var phoneSubmitBtn = document.getElementById("phone-popup-submit");
    var listFieldset = document.getElementById("list-phone-fieldset");
    var listGateBanner = document.getElementById("phone-gate-banner");
    var requestBlockedBanner = document.getElementById("request-phone-blocked-msg");

    var pendingPhoneSubmitForm = null;
    var activeGateMode = "";
    var prevPhoneFocusEl = null;

    function setPhoneFieldError(msg) {
      if (phoneFieldWrap) {
        phoneFieldWrap.classList.toggle("form-field--error", Boolean(msg));
      }
      if (phoneDigitsInput) {
        phoneDigitsInput.setAttribute("aria-invalid", msg ? "true" : "false");
      }
      if (phoneErrorEl) {
        phoneErrorEl.textContent = msg || "";
        phoneErrorEl.hidden = !msg;
      }
    }

    function normalizeTenDigits(rawVal) {
      return String(rawVal || "").replace(/\D/g, "").slice(0, 10);
    }

    function closePhoneModal(wasSaved) {
      if (phoneModal.hidden) {
        return;
      }
      phoneModal.hidden = true;
      document.body.classList.remove("apk-modal-open");

      if (!wasSaved) {
        // Closing the popup must block listing and requesting until a phone number is saved.
        pendingPhoneSubmitForm = null;
        if (listFieldset && document.body.getAttribute("data-user-has-phone") !== "true") {
          listFieldset.disabled = true;
        }
        if (activeGateMode === "request" && requestBlockedBanner) {
          requestBlockedBanner.hidden = false;
          var retryRequestBtn = requestBlockedBanner.querySelector("[data-open-phone-modal]");
          if (retryRequestBtn) {
            retryRequestBtn.focus();
            return;
          }
        }
        if (activeGateMode === "list" && listGateBanner) {
          var retryListBtn = listGateBanner.querySelector("[data-open-phone-modal]");
          if (retryListBtn) {
            retryListBtn.focus();
            return;
          }
        }
        if (prevPhoneFocusEl && typeof prevPhoneFocusEl.focus === "function") {
          prevPhoneFocusEl.focus();
        }
      }
    }

    openPhoneModal = function (sourceForm, modeLabel) {
      pendingPhoneSubmitForm = sourceForm || null;
      activeGateMode = modeLabel || (sourceForm && sourceForm.getAttribute("data-phone-gate")) || "";
      prevPhoneFocusEl = document.activeElement;
      setPhoneFieldError("");
      phoneModal.hidden = false;
      document.body.classList.add("apk-modal-open");
      if (phoneDigitsInput) {
        try {
          phoneDigitsInput.focus({ preventScroll: true });
        } catch (_err) {
          phoneDigitsInput.focus();
        }
      } else if (phoneDialog) {
        phoneDialog.focus();
      }
    };

    if (phoneDigitsInput) {
      phoneDigitsInput.addEventListener("input", function () {
        var clean = normalizeTenDigits(phoneDigitsInput.value);
        if (phoneDigitsInput.value !== clean) {
          phoneDigitsInput.value = clean;
        }
        if (clean.length === 10) {
          setPhoneFieldError("");
        }
      });

      phoneDigitsInput.addEventListener("paste", function (event) {
        if (!event.clipboardData) {
          return;
        }
        event.preventDefault();
        var pastedDigits = event.clipboardData.getData("text").replace(/\D/g, "");
        if (pastedDigits.length === 12 && pastedDigits.indexOf("91") === 0) {
          pastedDigits = pastedDigits.slice(2);
        } else if (pastedDigits.length === 11 && pastedDigits.indexOf("0") === 0) {
          pastedDigits = pastedDigits.slice(1);
        }
        phoneDigitsInput.value = pastedDigits.slice(0, 10);
        if (phoneDigitsInput.value.length === 10) {
          setPhoneFieldError("");
        }
      });
    }

    phoneModal.querySelectorAll("[data-phone-dismiss]").forEach(function (el) {
      el.addEventListener("click", function () {
        closePhoneModal(false);
      });
    });

    document.querySelectorAll("[data-open-phone-modal]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-open-phone-modal") || "";
        openPhoneModal(null, mode);
      });
    });

    document.addEventListener("keydown", function (event) {
      if (phoneModal.hidden) {
        return;
      }
      if (event.key === "Escape") {
        closePhoneModal(false);
        return;
      }
      trapModalTab(phoneDialog, event);
    });

    if (phoneForm) {
      phoneForm.addEventListener("submit", function (event) {
        event.preventDefault();
        var digits = phoneDigitsInput ? normalizeTenDigits(phoneDigitsInput.value) : "";
        if (phoneDigitsInput) {
          phoneDigitsInput.value = digits;
        }
        if (!/^\d{10}$/.test(digits)) {
          setPhoneFieldError(
            digits.length
              ? "Enter all 10 digits (" + digits.length + " of 10 entered)."
              : "Enter a 10-digit mobile number."
          );
          if (phoneDigitsInput) {
            phoneDigitsInput.focus();
          }
          return;
        }

        setPhoneFieldError("");
        if (phoneSubmitBtn) {
          phoneSubmitBtn.disabled = true;
          phoneSubmitBtn.textContent = "Saving...";
        }

        fetch(phoneForm.getAttribute("action") || "/profile/phone", {
          method: "POST",
          body: new FormData(phoneForm),
          headers: {
            "X-Requested-With": "XMLHttpRequest",
            Accept: "application/json"
          }
        })
          .then(function (resp) {
            return resp
              .json()
              .catch(function () {
                return { ok: false, error: "Could not save phone number. Refresh and try again." };
              })
              .then(function (data) {
                return { statusOk: resp.ok, data: data };
              });
          })
          .then(function (result) {
            if (!result.statusOk || !result.data || !result.data.ok) {
              setPhoneFieldError(
                (result.data && result.data.error) || "Enter a valid 10-digit mobile number."
              );
              if (phoneDigitsInput) {
                phoneDigitsInput.focus();
              }
              return;
            }

            // Phone is now saved in profile: unlock listing/requesting and submit any waiting form.
            document.body.setAttribute("data-user-has-phone", "true");
            document.querySelectorAll("[data-phone-gate]").forEach(function (gatedForm) {
              gatedForm.removeAttribute("data-phone-gate");
              gatedForm.removeAttribute("data-phone-gate-auto");
            });
            if (listFieldset) {
              listFieldset.disabled = false;
            }
            if (listGateBanner) {
              listGateBanner.hidden = true;
            }
            if (requestBlockedBanner) {
              requestBlockedBanner.hidden = true;
            }

            var formToSubmit = pendingPhoneSubmitForm;
            pendingPhoneSubmitForm = null;
            closePhoneModal(true);
            window.dispatchEvent(new Event("resize"));

            if (formToSubmit) {
              if (typeof formToSubmit.requestSubmit === "function") {
                formToSubmit.requestSubmit();
              } else {
                formToSubmit.submit();
              }
            } else {
              var titleInput = document.getElementById("title");
              if (titleInput && !titleInput.disabled) {
                titleInput.focus();
              }
            }
          })
          .catch(function () {
            setPhoneFieldError("Network error while saving your phone number. Please try again.");
          })
          .finally(function () {
            if (phoneSubmitBtn) {
              phoneSubmitBtn.disabled = false;
              phoneSubmitBtn.textContent = "Save number";
            }
          });
      });
    }

    var autoGateForm = document.querySelector('[data-phone-gate="list"][data-phone-gate-auto="true"]');
    if (autoGateForm && document.body.getAttribute("data-user-has-phone") !== "true") {
      openPhoneModal(null, "list");
    }
  }

  // Confirm destructive actions, enforce phone gate on submission, and prevent double-submission.
  document.addEventListener("submit", function (event) {
    var form = event.target;
    if (!form || form.tagName !== "FORM") {
      return;
    }
    if (event.defaultPrevented || form.hasAttribute("data-phone-popup-form")) {
      return;
    }
    if (
      form.hasAttribute("data-phone-gate") &&
      document.body.getAttribute("data-user-has-phone") !== "true"
    ) {
      event.preventDefault();
      if (openPhoneModal) {
        openPhoneModal(form, form.getAttribute("data-phone-gate") || "");
      }
      return;
    }
    if (form.dataset.submitting === "true") {
      event.preventDefault();
      return;
    }
    var confirmMessage = form.getAttribute("data-confirm");
    if (confirmMessage && !window.confirm(confirmMessage)) {
      event.preventDefault();
      return;
    }
    form.dataset.submitting = "true";
    var buttons = form.querySelectorAll('button[type="submit"], input[type="submit"]');
    window.setTimeout(function () {
      buttons.forEach(function (btn) {
        btn.disabled = true;
      });
    }, 0);
  });

  // Restore submit buttons if a user navigates back via browser history cache.
  window.addEventListener("pageshow", function () {
    document.querySelectorAll("form[data-submitting]").forEach(function (form) {
      delete form.dataset.submitting;
      form.querySelectorAll('button[type="submit"], input[type="submit"]').forEach(function (btn) {
        btn.disabled = false;
      });
    });
  });

  // Toggle price and max borrow days fields on item create/edit form cleanly.
  function bindSelectToggle(selectId, wrapperId, targetValue) {
    var selectEl = document.getElementById(selectId);
    var wrapperEl = document.getElementById(wrapperId);
    if (!selectEl || !wrapperEl) {
      return;
    }
    function syncField() {
      wrapperEl.hidden = selectEl.value !== targetValue;
    }
    syncField();
    selectEl.addEventListener("change", syncField);
  }
  bindSelectToggle("mode", "price-field-wrapper", "paid");
  bindSelectToggle("borrow_limit_type", "max-days-field-wrapper", "limited");

  // Collapsible filter drawer on mobile for Browse page.
  var filterToggle = document.getElementById("filter-toggle");
  var filterDrawer = document.getElementById("browse-filters");
  if (filterToggle && filterDrawer) {
    filterToggle.addEventListener("click", function () {
      var isOpen = filterDrawer.classList.toggle("is-open");
      filterToggle.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
  }

  // Item detail gallery thumbnail switcher and image error fallback.
  var mainPhoto = document.getElementById("detail-main-photo");
  var thumbBtns = document.querySelectorAll("[data-gallery-thumb]");
  if (mainPhoto && thumbBtns.length) {
    thumbBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var newSrc = btn.getAttribute("data-full-src");
        if (newSrc) {
          mainPhoto.src = newSrc;
          mainPhoto.hidden = false;
        }
        thumbBtns.forEach(function (other) {
          other.classList.remove("is-selected");
          other.setAttribute("aria-pressed", "false");
        });
        btn.classList.add("is-selected");
        btn.setAttribute("aria-pressed", "true");
      });
    });
  }

  // Live borrow duration and estimated share helper on item detail page.
  var borrowForm = document.querySelector("[data-borrow-calc]");
  if (borrowForm) {
    var startInput = borrowForm.querySelector("#start_date");
    var endInput = borrowForm.querySelector("#end_date");
    var daysEl = borrowForm.querySelector("[data-calc-days]");
    var shareRowEl = borrowForm.querySelector("[data-calc-share-row]");
    var shareEl = borrowForm.querySelector("[data-calc-share]");
    var totalEl = borrowForm.querySelector("[data-calc-total]");
    var statusCalcEl = borrowForm.querySelector("[data-calc-status]");
    var modeVal = borrowForm.getAttribute("data-mode") || "free";
    var rateVal = parseFloat(borrowForm.getAttribute("data-rate") || "0") || 0;
    var depositVal = parseFloat(borrowForm.getAttribute("data-deposit") || "0") || 0;
    var rawMaxDays = borrowForm.getAttribute("data-max-days") || "";
    var maxDaysVal = rawMaxDays ? parseInt(rawMaxDays, 10) : null;

    function formatInrClient(amount) {
      var rounded = Math.round(amount * 100) / 100;
      var hasDecimals = Math.abs(rounded - Math.round(rounded)) > 0.001;
      return "\u20B9" + rounded.toLocaleString("en-IN", {
        minimumFractionDigits: hasDecimals ? 2 : 0,
        maximumFractionDigits: 2
      });
    }

    function defaultTotalLabel() {
      if (modeVal === "free" && depositVal > 0) {
        return formatInrClient(depositVal) + " (deposit)";
      }
      if (modeVal === "free") {
        return "Free";
      }
      if (depositVal > 0) {
        return formatInrClient(rateVal) + " / day + " + formatInrClient(depositVal);
      }
      return formatInrClient(rateVal) + " / day";
    }

    function updateBorrowEstimate() {
      if (!startInput || !endInput || !daysEl || !totalEl) {
        return;
      }
      var sRaw = startInput.value;
      var eRaw = endInput.value;
      if (!sRaw || !eRaw) {
        daysEl.textContent = "Select start and end dates";
        if (shareRowEl) shareRowEl.hidden = true;
        totalEl.textContent = defaultTotalLabel();
        if (statusCalcEl) {
          statusCalcEl.hidden = true;
          statusCalcEl.textContent = "";
        }
        return;
      }
      var sDate = new Date(sRaw + "T00:00:00");
      var eDate = new Date(eRaw + "T00:00:00");
      if (isNaN(sDate.getTime()) || isNaN(eDate.getTime())) {
        return;
      }
      var diffDays = Math.round((eDate.getTime() - sDate.getTime()) / 86400000) + 1;
      if (diffDays <= 0) {
        daysEl.textContent = "End date must be on or after start date";
        if (shareRowEl) shareRowEl.hidden = true;
        totalEl.textContent = defaultTotalLabel();
        if (statusCalcEl) {
          statusCalcEl.textContent = "Choose an end date on or after the start date.";
          statusCalcEl.hidden = false;
        }
        return;
      }
      daysEl.textContent = diffDays + (diffDays === 1 ? " day" : " days");
      if (maxDaysVal && diffDays > maxDaysVal && statusCalcEl) {
        var maxUnit = maxDaysVal === 1 ? "day" : "days";
        statusCalcEl.textContent = "Owner allows borrowing this item for at most " + maxDaysVal + " " + maxUnit + ".";
        statusCalcEl.hidden = false;
      } else if (statusCalcEl) {
        statusCalcEl.hidden = true;
        statusCalcEl.textContent = "";
      }
      var rentalTotal = modeVal === "free" ? 0 : diffDays * rateVal;
      if (shareRowEl && shareEl) {
        shareEl.textContent = formatInrClient(rentalTotal);
        shareRowEl.hidden = modeVal === "free";
      }
      var combined = rentalTotal + depositVal;
      if (combined <= 0) {
        totalEl.textContent = "Free";
      } else if (modeVal === "free" && depositVal > 0) {
        totalEl.textContent = formatInrClient(depositVal) + " (deposit)";
      } else {
        totalEl.textContent = formatInrClient(combined);
      }
    }

    if (startInput && endInput) {
      startInput.addEventListener("change", updateBorrowEstimate);
      endInput.addEventListener("change", updateBorrowEstimate);
      updateBorrowEstimate();
    }
  }

  // Scroll and focus validation errors on load so failed submissions never go unnoticed.
  var errorSummaryEl = document.querySelector("[data-error-summary]");
  var firstInvalidField = document.querySelector(".form-field--error .form-control");
  if (errorSummaryEl) {
    if (errorSummaryEl.getAttribute("data-focus-summary") === "true") {
      errorSummaryEl.scrollIntoView({ behavior: "auto", block: "center" });
      errorSummaryEl.focus();
    } else if (firstInvalidField) {
      firstInvalidField.focus();
    }
  }
  document.querySelectorAll(".form-field--error .form-control").forEach(function (ctrl) {
    ctrl.addEventListener("input", function () {
      var wrapper = ctrl.closest(".form-field");
      if (wrapper) {
        wrapper.classList.remove("form-field--error");
      }
      ctrl.setAttribute("aria-invalid", "false");
    }, { once: true });
  });

  // Warn immediately if selected item photos exceed 3 MB each or 4 MB combined.
  var photoInput = document.getElementById("photos");
  var photoWarnEl = document.getElementById("photo-client-warning");
  if (photoInput && photoWarnEl) {
    photoInput.addEventListener("change", function () {
      var files = Array.prototype.slice.call(photoInput.files || []);
      var maxEach = 3 * 1024 * 1024;
      var maxTotal = 4 * 1024 * 1024;
      var totalSize = 0;
      var badMsg = "";
      files.forEach(function (f) {
        totalSize += f.size || 0;
        var lower = (f.name || "").toLowerCase();
        if (!/\.(jpe?g|png|webp)$/.test(lower)) {
          badMsg = "Only jpg, jpeg, png, and webp images are supported.";
        } else if (f.size > maxEach && !badMsg) {
          badMsg = "One of your selected photos is over 3 MB. Choose a smaller photo.";
        }
      });
      if (!badMsg && totalSize > maxTotal) {
        badMsg = "Combined photo upload exceeds 4 MB. Upload fewer or smaller photos.";
      }
      photoWarnEl.textContent = badMsg;
      photoWarnEl.hidden = !badMsg;
    });
  }

  document.querySelectorAll("[data-photo-fallback]").forEach(function (imgEl) {
    imgEl.addEventListener("error", function () {
      imgEl.hidden = true;
      var msg = imgEl.parentElement && imgEl.parentElement.querySelector(".photo-error-msg");
      if (msg) {
        msg.hidden = false;
      }
    });
  });

  // 4. All-India cascading State/UT -> District dropdowns + optional Leaflet map picker & auto-estimate.
  document.querySelectorAll("[data-address-group]").forEach(function (group) {
    var districtsScript = group.querySelector("[data-districts-json]");
    var districtsMap = {};
    if (districtsScript) {
      try {
        districtsMap = JSON.parse(districtsScript.textContent || "{}") || {};
      } catch (_err) {
        districtsMap = {};
      }
    }

    var stateSelect = group.querySelector("[data-state-select]");
    var districtSelect = group.querySelector("[data-district-select]");
    var houseInput = group.querySelector("[data-addr-house]");
    var streetInput = group.querySelector("[data-addr-street]");
    var localityInput = group.querySelector("[data-addr-locality]");
    var pincodeInput = group.querySelector("[data-addr-pincode]");
    var mapEl = group.querySelector("[data-location-map]");

    function populateDistricts(stateVal, preserveDistrict) {
      if (!districtSelect) {
        return;
      }
      var list = (stateVal && districtsMap[stateVal]) || [];
      var activeLabel = districtSelect.getAttribute("data-blank-label") || "Select district";
      districtSelect.innerHTML = "";

      var firstOpt = document.createElement("option");
      firstOpt.value = "";
      if (!stateVal || !list.length) {
        firstOpt.textContent = "Select State / UT first";
        districtSelect.appendChild(firstOpt);
        districtSelect.value = "";
        districtSelect.disabled = true;
        return;
      }

      firstOpt.textContent = activeLabel;
      districtSelect.appendChild(firstOpt);
      list.forEach(function (distName) {
        var opt = document.createElement("option");
        opt.value = distName;
        opt.textContent = distName;
        districtSelect.appendChild(opt);
      });
      districtSelect.disabled = false;
      if (preserveDistrict && list.indexOf(preserveDistrict) !== -1) {
        districtSelect.value = preserveDistrict;
      } else {
        districtSelect.value = "";
      }
    }

    if (stateSelect && districtSelect) {
      var initialDist = districtSelect.value;
      if (!stateSelect.value) {
        populateDistricts("", "");
      } else if (Object.keys(districtsMap).length) {
        populateDistricts(stateSelect.value, initialDist);
      }

      stateSelect.addEventListener("change", function () {
        if (Object.keys(districtsMap).length || !stateSelect.value) {
          populateDistricts(stateSelect.value, "");
          return;
        }
        fetch("/api/locations/districts?state_ut=" + encodeURIComponent(stateSelect.value))
          .then(function (r) {
            return r.json();
          })
          .then(function (data) {
            if (data && Array.isArray(data.districts)) {
              districtsMap[stateSelect.value] = data.districts;
              populateDistricts(stateSelect.value, "");
            }
          })
          .catch(function () {});
      });
    }

    if (pincodeInput) {
      pincodeInput.addEventListener("input", function () {
        var cleaned = String(pincodeInput.value || "").replace(/\D/g, "").slice(0, 6);
        if (pincodeInput.value !== cleaned) {
          pincodeInput.value = cleaned;
        }
      });
    }

    if (!mapEl) {
      return;
    }

    var latInput = document.getElementById(mapEl.dataset.latInput || "latitude");
    var lngInput = document.getElementById(mapEl.dataset.lngInput || "longitude");
    var toggleBtn = group.querySelector("[data-map-toggle]");
    var mapPanel = group.querySelector("[data-map-panel]");
    var estimateBtn = group.querySelector("[data-estimate-location]");
    var clearBtn = group.querySelector("[data-clear-location]");
    var statusEl = group.querySelector("[data-map-status]");

    var defaultLat = parseFloat(mapEl.dataset.defaultLat || "20.5937");
    var defaultLng = parseFloat(mapEl.dataset.defaultLng || "78.9629");
    var leafletMap = null;
    var leafletMarker = null;
    var manualPin = Boolean(
      latInput && lngInput && latInput.value.trim() && lngInput.value.trim()
    );
    var estimateTimer = null;

    function roundToSix(num) {
      return (Math.round(num * 1000000) / 1000000).toFixed(6);
    }

    function setStatus(text, isError) {
      if (!statusEl) {
        return;
      }
      statusEl.textContent = text;
      statusEl.classList.toggle("map-status--error", Boolean(isError));
    }

    function ensureMapInitialized() {
      if (leafletMap || typeof L === "undefined") {
        return;
      }
      var existingLat = latInput ? parseFloat(latInput.value) : NaN;
      var existingLng = lngInput ? parseFloat(lngInput.value) : NaN;
      var hasCoords = !isNaN(existingLat) && !isNaN(existingLng);
      var startLat = hasCoords ? existingLat : defaultLat;
      var startLng = hasCoords ? existingLng : defaultLng;
      var startZoom = hasCoords ? 13 : 5;

      leafletMap = L.map(mapEl).setView([startLat, startLng], startZoom);

      var tileLayer = L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        maxZoom: 18,
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
      });

      var tileErrorShown = false;
      tileLayer.on("tileerror", function () {
        if (!tileErrorShown) {
          tileErrorShown = true;
          setStatus(
            "Map tiles could not load cleanly. Your address will still be estimated automatically.",
            true
          );
        }
      });
      tileLayer.addTo(leafletMap);

      window.setTimeout(function () {
        if (leafletMap) {
          leafletMap.invalidateSize(false);
        }
      }, 150);
      window.addEventListener("load", function () {
        if (leafletMap) {
          leafletMap.invalidateSize(false);
        }
      });
      if (typeof ResizeObserver !== "undefined") {
        new ResizeObserver(function () {
          if (leafletMap) {
            leafletMap.invalidateSize(false);
          }
        }).observe(mapEl);
      }

      if (hasCoords) {
        updateMarker(existingLat, existingLng, true);
        setStatus(
          "Selected pin coordinates: " + roundToSix(existingLat) + ", " + roundToSix(existingLng),
          false
        );
      } else {
        setStatus(
          "Optional: click on the map to drop a pin, or enter your address above to estimate automatically.",
          false
        );
      }

      leafletMap.on("click", function (e) {
        manualPin = true;
        setCoordinates(e.latlng.lat, e.latlng.lng, false, true);
      });
    }

    function updateMarker(lat, lng, shouldPan) {
      if (!leafletMap || typeof L === "undefined") {
        return;
      }
      if (!leafletMarker) {
        leafletMarker = L.marker([lat, lng], { draggable: true }).addTo(leafletMap);
        leafletMarker.on("dragend", function () {
          var pos = leafletMarker.getLatLng();
          manualPin = true;
          syncInputsFromCoords(pos.lat, pos.lng, true);
        });
      } else {
        leafletMarker.setLatLng([lat, lng]);
      }
      if (shouldPan) {
        leafletMap.setView([lat, lng], Math.max(leafletMap.getZoom(), 13));
      }
    }

    function syncInputsFromCoords(lat, lng, isManual) {
      var rLat = roundToSix(lat);
      var rLng = roundToSix(lng);
      if (latInput) {
        latInput.value = rLat;
      }
      if (lngInput) {
        lngInput.value = rLng;
      }
      if (isManual) {
        setStatus("Pinned location on map: " + rLat + ", " + rLng, false);
      } else {
        setStatus(
          "Estimated location marked on map from address: " +
            rLat +
            ", " +
            rLng +
            " (click map to adjust)",
          false
        );
      }
    }

    function setCoordinates(lat, lng, shouldPan, isManual) {
      syncInputsFromCoords(lat, lng, isManual);
      updateMarker(lat, lng, Boolean(shouldPan));
    }

    function clearCoordinates() {
      manualPin = false;
      if (latInput) {
        latInput.value = "";
      }
      if (lngInput) {
        lngInput.value = "";
      }
      if (leafletMap && leafletMarker) {
        leafletMap.removeLayer(leafletMarker);
        leafletMarker = null;
      }
      setStatus("Pin cleared. Location will be estimated automatically from your address.", false);
    }

    function openMapPanel() {
      if (mapPanel && mapPanel.hidden) {
        mapPanel.hidden = false;
      }
      if (toggleBtn) {
        toggleBtn.setAttribute("aria-expanded", "true");
      }
      ensureMapInitialized();
      window.setTimeout(function () {
        if (leafletMap) {
          leafletMap.invalidateSize(true);
        }
      }, 60);
    }

    function runAddressEstimate(openPanel) {
      var sVal = stateSelect ? stateSelect.value.trim() : "";
      var dVal = districtSelect ? districtSelect.value.trim() : "";
      var lVal = localityInput ? localityInput.value.trim() : "";
      var stVal = streetInput ? streetInput.value.trim() : "";
      var pVal = pincodeInput ? pincodeInput.value.trim() : "";
      var hasReadyAddress = Boolean((sVal && dVal) || /^[1-9][0-9]{5}$/.test(pVal));
      if (!hasReadyAddress) {
        return;
      }
      var query =
        "/api/locations/estimate?state_ut=" +
        encodeURIComponent(sVal) +
        "&district=" +
        encodeURIComponent(dVal) +
        "&locality=" +
        encodeURIComponent(lVal) +
        "&street=" +
        encodeURIComponent(stVal) +
        "&pincode=" +
        encodeURIComponent(pVal);

      fetch(query, { headers: { Accept: "application/json" } })
        .then(function (resp) {
          return resp.ok ? resp.json() : null;
        })
        .then(function (data) {
          if (!data || !data.ok || manualPin) {
            return;
          }
          var estLat = parseFloat(data.latitude);
          var estLng = parseFloat(data.longitude);
          if (isNaN(estLat) || isNaN(estLng)) {
            return;
          }
          if (openPanel) {
            openMapPanel();
          }
          setCoordinates(estLat, estLng, true, false);
        })
        .catch(function () {});
    }

    function scheduleAutoEstimate() {
      if (manualPin) {
        return;
      }
      window.clearTimeout(estimateTimer);
      estimateTimer = window.setTimeout(function () {
        runAddressEstimate(false);
      }, 450);
    }

    if (clearBtn) {
      clearBtn.addEventListener("click", clearCoordinates);
    }

    if (estimateBtn) {
      estimateBtn.addEventListener("click", function () {
        manualPin = false;
        openMapPanel();
        runAddressEstimate(true);
      });
    }

    if (toggleBtn && mapPanel) {
      toggleBtn.addEventListener("click", function () {
        var willOpen = mapPanel.hidden;
        if (willOpen) {
          openMapPanel();
          if (!manualPin && !(latInput && latInput.value.trim())) {
            runAddressEstimate(false);
          }
        } else {
          mapPanel.hidden = true;
          toggleBtn.setAttribute("aria-expanded", "false");
        }
      });
    }

    if (districtSelect) {
      districtSelect.addEventListener("change", scheduleAutoEstimate);
    }
    if (localityInput) {
      localityInput.addEventListener("change", scheduleAutoEstimate);
    }
    if (houseInput) {
      houseInput.addEventListener("change", scheduleAutoEstimate);
    }
    if (streetInput) {
      streetInput.addEventListener("change", scheduleAutoEstimate);
    }
    if (pincodeInput) {
      pincodeInput.addEventListener("input", function () {
        if (/^[1-9][0-9]{5}$/.test(pincodeInput.value.trim())) {
          scheduleAutoEstimate();
        }
      });
      pincodeInput.addEventListener("change", scheduleAutoEstimate);
    }

    function syncMarkerFromInputs() {
      if (!latInput || !lngInput) {
        return;
      }
      var rawLat = latInput.value.trim();
      var rawLng = lngInput.value.trim();
      if (!rawLat && !rawLng) {
        manualPin = false;
        if (leafletMap && leafletMarker) {
          leafletMap.removeLayer(leafletMarker);
          leafletMarker = null;
        }
        return;
      }
      var iLat = parseFloat(rawLat);
      var iLng = parseFloat(rawLng);
      if (
        !isNaN(iLat) &&
        !isNaN(iLng) &&
        iLat >= -90 &&
        iLat <= 90 &&
        iLng >= -180 &&
        iLng <= 180
      ) {
        manualPin = true;
        updateMarker(iLat, iLng, true);
        setStatus("Selected coordinates: " + roundToSix(iLat) + ", " + roundToSix(iLng), false);
      }
    }

    if (latInput) {
      latInput.addEventListener("change", syncMarkerFromInputs);
    }
    if (lngInput) {
      lngInput.addEventListener("change", syncMarkerFromInputs);
    }

    if (typeof L === "undefined") {
      mapEl.innerHTML =
        '<div class="map-fallback">Map library could not load. Location will be estimated automatically from your address or coordinate fields below.</div>';
      setStatus("Map offline — address estimation and coordinate inputs still work.", true);
    } else if (!mapPanel || !mapPanel.hidden) {
      ensureMapInitialized();
      if (!manualPin && ((districtSelect && districtSelect.value) || (pincodeInput && /^[1-9][0-9]{5}$/.test(pincodeInput.value)))) {
        runAddressEstimate(false);
      }
    }
  });

  // 5. One-time Android phone browser popup inviting link visitors to download the APK.
  var apkModal = document.getElementById("apk-install-modal");
  if (apkModal) {
    var APK_SEEN_KEY = "swapspace_apk_prompt_seen";
    var IN_APP_SESSION_KEY = "swapspace_in_android_app";

    function readCookieFlag(name) {
      try {
        return document.cookie.split(";").some(function (part) {
          return part.trim().indexOf(name + "=1") === 0;
        });
      } catch (_err) {
        return false;
      }
    }

    function markApkPromptSeen() {
      try {
        window.localStorage.setItem(APK_SEEN_KEY, "1");
      } catch (_err) {}
      try {
        document.cookie = APK_SEEN_KEY + "=1; path=/; max-age=31536000; SameSite=Lax";
      } catch (_err) {}
    }

    function hasSeenApkPrompt() {
      try {
        if (window.localStorage.getItem(APK_SEEN_KEY) === "1") {
          return true;
        }
      } catch (_err) {}
      return readCookieFlag(APK_SEEN_KEY);
    }

    function matchesDisplayMode(mode) {
      return Boolean(
        window.matchMedia &&
          window.matchMedia("(display-mode: " + mode + ")").matches
      );
    }

    function isRunningInDownloadedApp() {
      var ref = (document.referrer || "").toLowerCase();
      if (ref.indexOf("android-app://app.swapspace.") === 0) {
        try {
          window.sessionStorage.setItem(IN_APP_SESSION_KEY, "1");
        } catch (_err) {}
        return true;
      }
      try {
        if (window.sessionStorage.getItem(IN_APP_SESSION_KEY) === "1") {
          return true;
        }
      } catch (_err) {}

      // Installed TWA and installed PWAs run outside normal browser tabs in standalone modes.
      if (
        matchesDisplayMode("standalone") ||
        matchesDisplayMode("fullscreen") ||
        matchesDisplayMode("minimal-ui") ||
        matchesDisplayMode("window-controls-overlay") ||
        window.navigator.standalone === true
      ) {
        try {
          window.sessionStorage.setItem(IN_APP_SESSION_KEY, "1");
        } catch (_err) {}
        return true;
      }
      return false;
    }

    function isAndroidPhoneBrowser() {
      var ua = navigator.userAgent || "";
      if (!/android/i.test(ua) || /iphone|ipad|ipod/i.test(ua)) {
        return false;
      }
      if (
        navigator.userAgentData &&
        navigator.userAgentData.platform === "Android" &&
        navigator.userAgentData.mobile === false
      ) {
        return false;
      }
      var hasMobileToken = /mobile/i.test(ua);
      var shortestScreenEdge = Math.min(window.screen.width || 999, window.screen.height || 999);
      return hasMobileToken || shortestScreenEdge <= 600;
    }

    var dialogPanel = apkModal.querySelector(".apk-modal__dialog");
    var downloadLink = apkModal.querySelector("[data-apk-download]");
    var previousFocusEl = null;

    function closeApkModal() {
      if (apkModal.hidden) {
        return;
      }
      markApkPromptSeen();
      apkModal.hidden = true;
      document.body.classList.remove("apk-modal-open");
      if (previousFocusEl && typeof previousFocusEl.focus === "function") {
        previousFocusEl.focus();
      }
    }

    function openApkModal() {
      markApkPromptSeen();
      previousFocusEl = document.activeElement;
      apkModal.hidden = false;
      document.body.classList.add("apk-modal-open");
      if (dialogPanel) {
        try {
          dialogPanel.focus({ preventScroll: true });
        } catch (_err) {
          dialogPanel.focus();
        }
      }
    }

    apkModal.querySelectorAll("[data-apk-dismiss]").forEach(function (el) {
      el.addEventListener("click", closeApkModal);
    });

    if (downloadLink) {
      downloadLink.addEventListener("click", function () {
        markApkPromptSeen();
        // Close after letting the browser initiate the APK file download cleanly.
        window.setTimeout(closeApkModal, 150);
      });
    }

    document.addEventListener("keydown", function (event) {
      if (apkModal.hidden) {
        return;
      }
      if (event.key === "Escape") {
        closeApkModal();
        return;
      }
      trapModalTab(dialogPanel, event);
    });

    var hasAutoPhonePrompt = Boolean(
      document.querySelector('[data-phone-gate="list"][data-phone-gate-auto="true"]') &&
        document.body.getAttribute("data-user-has-phone") !== "true"
    );

    if (
      !hasAutoPhonePrompt &&
      !isRunningInDownloadedApp() &&
      isAndroidPhoneBrowser() &&
      navigator.onLine !== false &&
      !hasSeenApkPrompt()
    ) {
      openApkModal();
    }
  }

  // 7. Web Push notification subscription UI + automatic token sync for logged-in users.
  function urlBase64ToUint8Array(base64String) {
    var padding = "=".repeat((4 - (base64String.length % 4)) % 4);
    var base64 = (base64String + padding).replace(/-/g, "+").replace(/_/g, "/");
    var rawData = window.atob(base64);
    var outputArray = new Uint8Array(rawData.length);
    for (var i = 0; i < rawData.length; i += 1) {
      outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
  }

  function getCsrfToken() {
    var meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? meta.getAttribute("content") || "" : "";
  }

  var vapidPublicKey = (document.body.getAttribute("data-vapid-public-key") || "").trim();
  var subscribeUrl = (document.body.getAttribute("data-push-subscribe-url") || "").trim();
  var unsubscribeUrl = (document.body.getAttribute("data-push-unsubscribe-url") || "").trim();

  function postPushJson(url, payload) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
        Accept: "application/json"
      },
      body: JSON.stringify(payload || {})
    }).then(function (resp) {
      return resp
        .json()
        .catch(function () {
          return { ok: false, error: "Server request failed." };
        })
        .then(function (data) {
          return { statusOk: resp.ok, data: data };
        });
    });
  }

  function sendSubscriptionToServer(sub) {
    if (!subscribeUrl || !sub || typeof sub.toJSON !== "function") {
      return Promise.resolve({ statusOk: false, data: { ok: false } });
    }
    return postPushJson(subscribeUrl, sub.toJSON());
  }

  var pushPanel = document.getElementById("push-settings-panel");
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").then(function (registration) {
      var supportsPush =
        "PushManager" in window &&
        "Notification" in window &&
        Boolean(registration && registration.pushManager);

      // Silently refresh existing granted subscription token on load for the current user.
      if (
        supportsPush &&
        vapidPublicKey &&
        subscribeUrl &&
        window.Notification &&
        Notification.permission === "granted"
      ) {
        registration.pushManager.getSubscription().then(function (existingSub) {
          if (existingSub) {
            sendSubscriptionToServer(existingSub).catch(function () {});
          }
        }).catch(function () {});
      }

      if (!pushPanel) {
        return;
      }

      var statusBadge = document.getElementById("push-status-badge");
      var statusNote = document.getElementById("push-status-note");
      var deviceCountNumEl = document.getElementById("push-device-count-num");
      var enableBtn = document.getElementById("push-enable-btn");
      var disableBtn = document.getElementById("push-disable-btn");
      var testForm = document.getElementById("push-test-form");
      var isConfigured = pushPanel.getAttribute("data-push-configured") === "true" && Boolean(vapidPublicKey);

      function updateLinkedCount(count) {
        var numeric = Number(count || 0);
        pushPanel.setAttribute("data-device-count", String(numeric));
        if (deviceCountNumEl) {
          deviceCountNumEl.textContent = String(numeric);
        }
        if (testForm) {
          testForm.hidden = numeric <= 0 || !isConfigured;
        }
      }

      function setPushUiState(badgeText, badgeClass, noteText, showEnable, showDisable) {
        if (statusBadge) {
          statusBadge.textContent = badgeText;
          statusBadge.className = "badge " + badgeClass;
        }
        if (statusNote && noteText) {
          statusNote.textContent = noteText;
        }
        if (enableBtn) {
          enableBtn.hidden = !showEnable;
          enableBtn.disabled = !isConfigured;
        }
        if (disableBtn) {
          disableBtn.hidden = !showDisable;
        }
      }

      if (!isConfigured) {
        setPushUiState(
          "Server not configured",
          "badge--neutral",
          "Push notification keys are not configured on this server yet. In-app Alerts still work normally.",
          true,
          false
        );
        return;
      }

      if (!supportsPush) {
        setPushUiState(
          "Not supported here",
          "badge--neutral",
          "This browser does not support background Web Push alerts. Use Chrome or the SWAPSPACE Android APK to receive phone alerts.",
          false,
          false
        );
        return;
      }

      function refreshPushUi() {
        var perm = Notification.permission;
        if (perm === "denied") {
          setPushUiState(
            "Blocked",
            "badge--warning",
            "Notifications are blocked in your browser or Android App Info settings. Turn notifications back on there, then reload.",
            false,
            false
          );
          return;
        }
        registration.pushManager.getSubscription().then(function (sub) {
          if (sub && perm === "granted") {
            setPushUiState(
              "Enabled on this device",
              "badge--success",
              "Alerts are enabled on this device. You will receive instant updates for borrow requests, due/overdue reminders, reviews, support replies, and announcements.",
              false,
              true
            );
            var serverCount = Number(pushPanel.getAttribute("data-device-count") || 0);
            if (testForm) {
              testForm.hidden = serverCount <= 0;
            }
          } else {
            setPushUiState(
              "Not enabled",
              "badge--neutral",
              "Turn on notifications to receive borrow request updates, due-date and overdue reminders, reviews, support replies, and announcements on this device.",
              true,
              false
            );
          }
        }).catch(function () {});
      }

      refreshPushUi();

      if (enableBtn) {
        enableBtn.addEventListener("click", function () {
          enableBtn.disabled = true;
          enableBtn.textContent = "Enabling...";

          Notification.requestPermission()
            .then(function (permission) {
              if (permission !== "granted") {
                refreshPushUi();
                return null;
              }
              return registration.pushManager
                .getSubscription()
                .then(function (existing) {
                  if (existing) {
                    return existing;
                  }
                  return registration.pushManager.subscribe({
                    userVisibleOnly: true,
                    applicationServerKey: urlBase64ToUint8Array(vapidPublicKey)
                  });
                });
            })
            .then(function (sub) {
              if (!sub) {
                return null;
              }
              return sendSubscriptionToServer(sub);
            })
            .then(function (result) {
              if (result && result.statusOk && result.data && result.data.ok) {
                updateLinkedCount(result.data.subscription_count);
                refreshPushUi();
              } else if (result) {
                setPushUiState(
                  "Setup failed",
                  "badge--warning",
                  (result.data && result.data.error) || "Could not save this device subscription. Please try again.",
                  true,
                  false
                );
              }
            })
            .catch(function () {
              setPushUiState(
                "Unavailable",
                "badge--warning",
                "Could not register push notifications in this browser session. Make sure you are on HTTPS and try again.",
                true,
                false
              );
            })
            .finally(function () {
              enableBtn.disabled = !isConfigured;
              enableBtn.textContent = "Enable notifications";
            });
        });
      }

      if (disableBtn) {
        disableBtn.addEventListener("click", function () {
          disableBtn.disabled = true;
          disableBtn.textContent = "Disabling...";
          var removedEndpoint = "";

          registration.pushManager
            .getSubscription()
            .then(function (sub) {
              if (!sub) {
                return null;
              }
              removedEndpoint = sub.endpoint;
              return sub.unsubscribe().then(function () {
                return postPushJson(unsubscribeUrl, { endpoint: removedEndpoint });
              });
            })
            .then(function (result) {
              if (result && result.statusOk && result.data && result.data.ok) {
                updateLinkedCount(result.data.subscription_count);
              } else if (removedEndpoint) {
                updateLinkedCount(0);
              }
              refreshPushUi();
            })
            .catch(function () {
              refreshPushUi();
            })
            .finally(function () {
              disableBtn.disabled = false;
              disableBtn.textContent = "Disable on this device";
            });
        });
      }
    }).catch(function () {});
  } else if (pushPanel) {
    var noSwBadge = document.getElementById("push-status-badge");
    var noSwNote = document.getElementById("push-status-note");
    var noSwBtn = document.getElementById("push-enable-btn");
    if (noSwBadge) {
      noSwBadge.textContent = "Not supported";
    }
    if (noSwNote) {
      noSwNote.textContent = "Background notifications require a supported browser or the SWAPSPACE Android APK.";
    }
    if (noSwBtn) {
      noSwBtn.hidden = true;
    }
  }
});

"use strict";

const forms = document.querySelectorAll(".autocomplete-form");

const recommendationFilter = document.querySelector(".recommendation-filters");
if (recommendationFilter) {
  const submitButton = recommendationFilter.querySelector(
    "button[type='submit']",
  );
  recommendationFilter.addEventListener("submit", function () {
    submitButton.textContent = "Applying Filters...";
    submitButton.disabled = true;
  });

  window.addEventListener("pageshow", function () {
    submitButton.textContent = "Apply Filters";
    submitButton.disabled = false;
  });
}

const backToTopButton = document.getElementById("back-to-top");
window.addEventListener("scroll", function () {
  if (window.scrollY > 400) {
    backToTopButton.hidden = false;
  } else {
    backToTopButton.hidden = true;
  }
});
backToTopButton.addEventListener("click", function () {
  window.scrollTo({
    top: 0,
    behavior: "smooth",
  });
});

forms.forEach(function (form) {
  // Maintain separate timer and request state for each search form.
  let timer;
  let requestId = 0;
  const resultContainer = form.querySelector(".autocomplete-results");
  const searchInput = form.querySelector("input");
  const searchButton = form.querySelector("button[type='submit']");

  window.addEventListener("pageshow", function () {
    searchButton.textContent = "Search";
    searchButton.disabled = false;
  });
  searchInput.addEventListener("input", function () {
    const query = searchInput.value.trim();
    // Debounce input to reduce unnecessary API requests.
    clearTimeout(timer);
    requestId++;
    const currentId = requestId;
    if (query.length >= 2) {
      timer = setTimeout(async function () {
        const url = "/api/search?query=";
        const fullUrl = url + encodeURIComponent(query);
        try {
          const response = await fetch(fullUrl);
          if (!response.ok) {
            throw new Error("HTTP error:" + response.status);
          }
          const data = await response.json();
          // Ignore outdated responses to prevent race conditions.
          if (requestId !== currentId) {
            return;
          }
          resultContainer.textContent = "";
          if (data.length === 0) {
            resultContainer.hidden = true;
          } else {
            resultContainer.hidden = false;
            data.forEach(function (media) {
              const mediaLabel = media.media_type === "movie" ? "Movie" : "TV Series";
              const suggestion = document.createElement("a");
              suggestion.textContent =
               media.primary_title + " (" + media.release_year + ")" + " " + mediaLabel;
              const path = media.media_type === "movie" ? "/movie/" : "/tv/";
              suggestion.href = path + media.imdb_id;
              suggestion.classList.add("autocomplete-item");
              resultContainer.appendChild(suggestion);
            });
          }
        } catch (error) {
          console.error(error);
          if (requestId !== currentId) {
            return;
          }
          resultContainer.textContent = "";
          resultContainer.hidden = true;
        }
      }, 300);
    } else {
      resultContainer.textContent = "";
      resultContainer.hidden = true;
    }
  });
  document.addEventListener("click", function (event) {
    if (!form.contains(event.target)) {
      resultContainer.hidden = true;
      clearTimeout(timer);
      requestId++;
    }
  });
  // Support keyboard navigation through autocomplete suggestions.
  form.addEventListener("keydown", function (event) {
    const suggestions = resultContainer.querySelectorAll(".autocomplete-item");
    const suggestionsArray = Array.from(suggestions);

    if (event.key === "Escape") {
      event.preventDefault();
      resultContainer.hidden = true;
      clearTimeout(timer);
      requestId++;
      searchInput.focus();
      return;
    }

    if (suggestions.length === 0 || resultContainer.hidden === true) {
      return;
    }

    const currentIndex = suggestionsArray.indexOf(document.activeElement);
    const nextIndex = currentIndex + 1;
    const previousIndex = currentIndex - 1;

    if (event.key === "ArrowDown") {
      event.preventDefault();
      if (nextIndex >= suggestionsArray.length) {
        return;
      }
      suggestionsArray[nextIndex].focus();
    }

    if (event.key === "ArrowUp") {
      event.preventDefault();
      if (previousIndex >= 0) {
        suggestionsArray[previousIndex].focus();
      } else {
        searchInput.focus();
      }
    }
  });
  form.addEventListener("submit", function () {
    searchButton.textContent = "Searching...";
    searchButton.disabled = true;
    resultContainer.hidden = true;
    clearTimeout(timer);
    requestId++;
  });
});

function replaceBrokenPoster(poster) {
  const placeholder = document.createElement("div");
  placeholder.classList.add("poster-placeholder");
  placeholder.textContent = "No Poster Available";
  poster.replaceWith(placeholder);
}

const posterImages = document.querySelectorAll(
  ".movie-poster img, .card-img-top",
);

posterImages.forEach(function (poster) {
  if (poster.complete && poster.naturalWidth === 0) {
    replaceBrokenPoster(poster);
    return;
  }

  poster.addEventListener("error", function () {
    replaceBrokenPoster(poster);
  });
});

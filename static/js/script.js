"use strict";

const forms = document.querySelectorAll(".autocomplete-form");

const recommendation_filter = document.querySelector(".recommendation-filters");
if (recommendation_filter) {
  const submit_button = recommendation_filter.querySelector("button[type='submit']");
  recommendation_filter.addEventListener("submit", function (event) {
    submit_button.textContent = "Applying Filters...";
    submit_button.disabled = true;
  });

  window.addEventListener("pageshow", function () {
    submit_button.textContent = "Apply Filters";
    submit_button.disabled = false;
  });
}

const backONTopButton = document.getElementById("back-to-top");
window.addEventListener("scroll", function (event) {
  if (window.scrollY > 400) {
    backONTopButton.hidden = false;
  } else {
    backONTopButton.hidden = true;
  }
  
});
backONTopButton.addEventListener("click", function () {
  window.scrollTo({
    top: 0,
    behavior: "smooth"
  });
});

forms.forEach(function (form) {
    // Maintain separate timer and request state for each search form.
  let timer;
  let requestId = 0;
  const result_container = form.querySelector(".autocomplete-results");
  const search_input = form.querySelector("input");
  const search_button = form.querySelector("button[type='submit']");
  
  window.addEventListener("pageshow", function() {
    search_button.textContent = "Search";
    search_button.disabled = false;
  });
  search_input.addEventListener("input", function () {
    const query = search_input.value.trim();
    // Debounce input to reduce unnecessary API requests.
    clearTimeout(timer);
    requestId++;
    const currentId = requestId;
    if (query.length >= 2) {
      timer = setTimeout(async function () {
        const url = "/api/search?query=";
        const full_url = url + encodeURIComponent(query);
        try {
          const fetched_url = await fetch(full_url);
          if (!fetched_url.ok) {
            throw new Error("HTTP error:" + fetched_url.status);
          }
          const data = await fetched_url.json();
        // Ignore outdated responses to prevent race conditions.
          if (requestId !== currentId) {
            return;
          }
          result_container.textContent = "";
          if (data.length === 0) {
            result_container.hidden = true;
          } else {
            result_container.hidden = false;
            data.forEach(function (movie) {
              const suggestion = document.createElement("a");
              suggestion.textContent =
                movie.primary_title + " (" + movie.release_year + ")";
              suggestion.href = "/movie/" + movie.imdb_id;
              suggestion.classList.add("autocomplete-item");
              result_container.appendChild(suggestion);
            });
          }
        } catch (error) {
          console.error(error);
          if (requestId !== currentId) {
            return;
          }
          result_container.textContent = "";
          result_container.hidden = true;
        }
      }, 300);
    } else {
      result_container.textContent = "";
      result_container.hidden = true;
    }
  });
  document.addEventListener("click", function (event) {
    if (!form.contains(event.target)) {
      result_container.hidden = true;
      clearTimeout(timer);
      requestId++;
    }
  });
  // Support keyboard navigation through autocomplete suggestions.
  form.addEventListener("keydown", function (event) {
    const suggestions = result_container.querySelectorAll(".autocomplete-item");
    const suggestionsArray = Array.from(suggestions);

    if (event.key === "Escape") {
      event.preventDefault();
      result_container.hidden = true;
      clearTimeout(timer);
      requestId++;
      search_input.focus();
      return;
    }

    if (suggestions.length === 0 || result_container.hidden === true) {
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
        search_input.focus();
      }
    }
  });
  form.addEventListener("submit", function(event) {
    search_button.textContent = "Searching...";
    search_button.disabled = true;
    result_container.hidden = true;
    clearTimeout(timer);
    requestId++;
  }
);
});

function replace_broken_poster(poster) {
  const placeholder = document.createElement("div");
  placeholder.classList.add("poster-placeholder");
  placeholder.textContent = "No poster Available";
  poster.replaceWith(placeholder);
};

const poster_images = document.querySelectorAll(".movie-poster img, .card-img-top");

poster_images.forEach(function (poster) {
  if (poster.complete && poster.naturalWidth === 0) {
    replace_broken_poster(poster);
    return;
  }

  poster.addEventListener("error", function () {
    replace_broken_poster(poster);
  });

});
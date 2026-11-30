function addCopyButtonToCode() {
    // get all code elements
    var allCodeBlocksElements = $("div.highlight pre");

    // For each element, add a copy button just after the code block
    allCodeBlocksElements.each(function (ii) {
        var currentId = "codeblock" + (ii + 1);
        $(this).attr('id', currentId);
        var clipButton = '<button class="btn copybtn" type="button" title="Copy to clipboard" aria-label="Copy to clipboard" data-clipboard-target="#' + currentId + '"><span class="fa fa-copy" aria-hidden="true"></span></button>';
        $(this).after(clipButton);
    });

    // Copy with the browser's clipboard API. (This used to rely on clipboard.js
    // from a CDN; when that failed to load, every script after it broke too.)
    $(document).on('click', 'button.copybtn', function () {
        var button = $(this);
        var target = document.querySelector(button.attr('data-clipboard-target'));
        if (!target || !navigator.clipboard) { return; }
        // skip line numbers and the console prompt markers
        var clone = target.cloneNode(true);
        $(clone).find('.linenos, .gp').remove();
        navigator.clipboard.writeText(clone.textContent).then(function () {
            button.addClass('copied');
            button.find('.fa').removeClass('fa-copy').addClass('fa-check');
            setTimeout(function () {
                button.removeClass('copied');
                button.find('.fa').removeClass('fa-check').addClass('fa-copy');
            }, 1500);
        });
    });
}

$(document).ready(function () {
    // Once the DOM is loaded for the page, attach clipboard buttons
    addCopyButtonToCode();


    // resize containers if toc is visible
    if ($(".localtoc").is(":visible")) {
        $('.document').addClass('document-toc');
    } else {
        $('.document').removeClass('document-toc');
    }


    // The right column (.localtoc) follows the page from aimms.js (stickyLocalToc), and stops above the footer.


    // cache the navigation links
    var $navigationLinks = $('.localtoc > ul > li > ul > li > a');
    // add class to the proper sections
    $navigationLinks.each(function() {
        var id = $(this).attr('href');
        $(id).addClass('js-section');
    })

    // cache (in reversed order) the sections
    var $sections = $($(".js-section").get().reverse());

    // map each section id to their corresponding navigation link
    var sectionIdTonavigationLink = {};
    $sections.each(function () {
        var id = $(this).attr('id');
        sectionIdTonavigationLink[id] = $('.localtoc > ul > li > ul > li > a[href=\\#' + id + ']');
    });


    // throttle function, enforces a minimum time interval
    function throttle(fn, interval) {
        var lastCall, timeoutId;
        return function () {
            var now = new Date().getTime();
            if (lastCall && now < (lastCall + interval)) {
                // if we are inside the interval we wait
                clearTimeout(timeoutId);
                timeoutId = setTimeout(function () {
                    lastCall = now;
                    fn.call();
                }, interval - (now - lastCall));
            } else {
                // otherwise, we directly call the function
                lastCall = now;
                fn.call();
            }
        };
    }

    function highlightNavigation() {
        // get the current vertical position of the scroll bar
        var scrollPosition = $(window).scrollTop();

        // iterate the sections
        $sections.each(function () {
            var currentSection = $(this);
            // get the position of the section
            var sectionTop = currentSection.offset().top;

            // if the user has scrolled over the top of the section
            if (scrollPosition >= sectionTop - 300) {
                // get the section id
                var id = currentSection.attr('id');
                // get the corresponding navigation link
                var $navigationLink = sectionIdTonavigationLink[id];
                // if the link is not active
                if (!$navigationLink.hasClass('active')) {
                    // remove .active class from all the links
                    $navigationLinks.removeClass('active');
                    // add .active class to the current link
                    $navigationLink.addClass('active');
                }
                // we have found our section, so we return false to exit the each loop
                return false;
            }
        });
    }

    $(window).scroll( throttle(highlightNavigation,100) );

    // if you don't want to throttle the function use this instead:
    // $(window).scroll( highlightNavigation );
});

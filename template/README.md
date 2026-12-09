# Pacific Reef profile README template

Copy this [starter README](./profile.md) to the root of your public GitHub profile repository, named `YOUR-USERNAME/YOUR-USERNAME`. Copy the [reef SVG](../assets/profile-reef.svg) into its `assets/` directory. The image path in the starter assumes that directory layout.

1. Edit the heading, introduction, image description, and contact links in your root README.
2. Open `assets/profile-reef.svg` in a text editor. Search for `Customize` to find the location, name, and caption. Update the SVG `<title>` as well. Write XML special characters as entities, for example `&amp;` for an ampersand. For a long name, lower the name’s `font-size` until it fits alongside the depth gauge.
3. Open the SVG in a browser to preview it. Reload to replay the descent. Turn on Reduce Motion in your OS or emulate `prefers-reduced-motion: reduce` in browser developer tools to check the still frame. Commit the README and SVG. The SVG is both the editable source and the published asset.

4. Copy `scripts/refresh.py` and optionally `.github/workflows/dive.yml` into the same relative locations. From your clone run `python3 scripts/refresh.py YOUR-USERNAME` with Python 3.9+ and system time zone data. Commit the updated README, reef, and generated chart. Preserve the dive comment markers and the reef gauge IDs when customizing.
5. Enable GitHub Actions for daily refresh at 12:37 UTC or choose **Refresh dive log → Run workflow** on the default branch. The workflow needs permission to push to that branch. The built-in repository token publishes the three output files. Fetching the calendar is anonymous.

The snapshot covers January 1 through the current Long Beach date. Each public calendar contribution adds one metre, including any anonymous activity counts the account holder already shares publicly. GitHub may revise counts later. Peak day shows the earliest tie. A fetch error, missing day, invalid tooltip, or mismatch with GitHub’s annual heading stops publication. Both SVGs respect reduced motion.

Inspired by the [Fathom template in README Templates](https://github.com/Dr-At0mic/README-Templates/tree/main/src/templates/fathom). This template uses independently drawn SVG artwork and animation.

You may copy, modify, and redistribute the original reef SVG and starter README for your own profile or template.

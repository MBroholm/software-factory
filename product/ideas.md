# Product ideas

The [project brief](../project-brief.md#scope) calls for a product in its own folder in the factory repository. Build the selected idea under `product/` and keep it comparable in scope to the brief's chess example, which breaks the game into roughly a dozen tasks. Track those tasks as issues in this repository and record any task dependencies in the issues.

- **Pantry planner** — Track ingredients and their expiry dates, view what to use soon, and make a shopping list.
- **Study timer** — Run configurable focus and break sessions, log completed sessions by subject, and review weekly totals.
- **Shared expense splitter** — Record who paid for each group expense, split costs among selected people, and show who owes whom.
- **Household inventory** — Record items by room or storage box, search by name, and track items lent to friends.
- **Garden journal** — Log plantings by bed, schedule watering reminders, and record harvest dates and yields.
- **Flashcard trainer** — Create and edit decks, rate recall after each card, and review cards when they are due.
- **Homelab Docker dashboard** — Open homelab services from one page without remembering port numbers. A first version could use Docker metadata to list running containers and show clickable links for web services with published ports. For example, if Jellyfin publishes host port 8096, its link could open `http://homelab:8096`. This is a feasible, small project and a good fit for a single-host homelab. The dashboard would need access to Docker metadata and a hostname reachable from the browser.

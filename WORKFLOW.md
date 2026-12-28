# AI Workflow

I'm describing the process I took to complete the task

## Preparation

1. Read the whole requirement file
2. Validated the existing tools in my environment and compared it with the requirements.
3. Added the missing tools for this project so the agent could use it.

## Prompting

- Started by asking for the project foundation. The only restriction was the technology to use.
- From the requirements I merged both requirements A and C because those were related.
- Initially, I asked a simple "argue against" to start drawing strict rules about each part.
- I missed to strictly create the technical decisions before sending the first requirement so a database migration was added. Auth0 was also considered, which was the only thing I pulled back later.
- I sent the second requirement to complement the first one.
- The final Technical decisions were sent to compare the actual plan status.
- The third and final requirement was sent just as a final check and the plan was finalized.
- The implementation started and finished with a full implementation of the 3 requirements + a db migration.
- There was a final issue with the Dockerfile that was not considered by me or the agent.

## Verification

- Read the main implementation.
- Collected a couple of things that I'd change in the final implementation/code based on conventions and code foundation.
  However, that was not changed because it was out of scope at the moment and there were no clear foundations defined for this project.
- Manual testing passed in both `localhost:8000/docs` and postman collection.

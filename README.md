# Linux Web Server — Week 5
## Local AI chat with CI/CD

This project runs an AI chat application on my CSC cPouta Ubuntu server.

## Technologies

- Python Flask and Gunicorn
- Ollama with Qwen 2.5 (0.5B)
- MariaDB for conversation history
- Nginx reverse proxy
- Github actions for automated testing and deployment

## Chat URLs

- http://193.166.24.178/week5/

## CI/CD

Every push and pull request runs Ruff and automated Python tests.

Successful pushes to the main branch will automatically deploy the application to server A.

## Security

Application passwords and SSH private keys are stored outside this repository.

## Week 4 and week 5 database peplication

The Week 5 AI chat runs on server A.

Chat conversations are stored in the `week5_chat`
MariaDB database on server A.

Because MariaDB replication was configured during Week 4,
the Week 5 database is also replicated to server B.

I verified that:

- The `week5_chat` database exists on server B.
- MariaDB replication is running successfully.
- Both replication threads report `Yes`.

Server B is configured as a read-only replica.
The AI chat application connects only to server A
for storing and retrieving messages.

This keeps all chat writes on the primary database.

Database replication provides a second copy of the data,
but it does not replace independent database backups.

## Application Architecture

The AI chat runs on server A in CSC cPouta.

Request flow:

Browser
  |
  v
Nginx (port 80)
  |
  v
Flask + Gunicorn (127.0.0.1:5002)
  |
  +----> Ollama (127.0.0.1:11434)
  |      Model: qwen2.5:0.5b
  |
  +----> MariaDB (week5_chat)
               |
               v
          Server B replica

The browser sends chat messages to Flask through Nginx.
Flask sends the messages to the local Ollama model and
stores the conversation history in MariaDB.

Each browser session has its own conversation.
Refreshing the page preserves the conversation history.

## CI/CD Pipeline

GitHub actions automatically runs after every push
and pull request.

On pull requests:
- Install Python dependencies.
- Run the Ruff linter.
- Run six automated Python tests.
- Do not deploy.

On pushes to main:
- Run the same linting and automated tests.
- Deploy only if all checks pass.
- Transfer the application files to server A using SSH.
- Install dependencies and update week 5 configurations.
- Test the Nginx configuration before reloading.
- Restart only the week 5 application service.
- Verify that /week5/health reports the deployed commit SHA.

The automated tests use mocked database and Ollama
functions, so they do not require production services.

## Deployment Security

The application runs as the dedicated Linux user
week5chat, which does not have an interactive login.

The separate Linux user week5deploy handles deployments
using a dedicated SSH key stored in GitHub actions secrets.

Application directory:
/opt/week5-chat

Environment file:
/etc/week5-chat.env

The environment file is owned by root:week5chat
and has permissions 640.

The application directory is owned by root:week5chat
and has permissions 750.

The MariaDB account week5_app has only SELECT and INSERT
permissions on the week5_chat database.

The application and Ollama listen only on localhost.
Only Nginx exposes the chat to the internet.

Week 5 was added using a separate Nginx snippet:
nginx/week5-chat.conf

The existing Nginx site was preserved, and earlier
websites continue working.

For GitHub-hosted deployment runners, TCP port 22
was opened to 0.0.0.0/0 in the cPouta security group.
This allows internet-wide SSH connection attempts.
Password authentication is disabled, SSH keys are
required, and deployment uses a dedicated account.

## Testing Results

- Six automated Python tests passed.
- Ruff linting passed.
- Chat messages received replies from the local model.
- Conversation history survived page refreshes.
- A new incognito browser session started empty.
- Multiple different Git commits deployed automatically.
- An intentionally failing test blocked deployment.
- The live health endpoint retained the previous SHA
  during the failed workflow.
- The pipeline returned to green after removing the test.
- The chat and Ollama restarted automatically after reboot.
- Earlier websites continued working after deployment.

## Problem Solved

The first automatic deployment failed because GitHub
actions could not read the multiline SSH private key.

I solved this by storing the key as Base64 in GitHub
actions secrets and decoding it during the workflow.

After this correction automatic SSH deployments worked.

## Server Evidence

The required server command outputs are saved in:

docs/server-evidence.txt

Sensitive authentication details were removed
before preparing the evidence for publication.
### Failed CI/CD Test Evidence

I intentionally introduced a failing automated test
to verify that GitHub Actions blocks deployment.

The test job failed, and the deployment job was skipped.
The production application continued running the
previous successful commit.

Failed workflow run:
https://github.com/konstaojala/linux-web-server-week5/actions/runs/45651222850

## AI Model and server resources

I chose the Qwen 2.5 0.5B language model because it is
small enough to run locally on my cPouta server.

Model: qwen2.5:0.5b
Inference server: Ollama
Hardware: CPU

Server resources:
- Total RAM: 7.6 GiB
- Available RAM with the model loaded: approximately 6.5 GiB
- Model download size: approximately 397 MB
- Model memory usage shown by ollama ps: approximately 486 MB
- Available disk before installation: approximately 74 GB
- Swap: 0 GB

The model runs on the CPU and responds successfully to
chat messages.

The server had sufficient resources so I did not need
to resize the instance.

Ollama listens only on 127.0.0.1:11434.
The Flask application listens only on 127.0.0.1:5002.

The public website is served through Nginx on port 80.

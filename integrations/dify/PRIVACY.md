# Privacy policy: Recallic plugin for Dify

Plugin author: recallic · Contact: [hello@recallic.com](mailto:hello@recallic.com)

## What the plugin sends, and where

The plugin talks to one server only: the Recallic server whose URL you enter in the plugin's credentials. That server
is run by you (or your organisation), not by the plugin's author.

* **Store memory** sends the `content` you or the model provide, the `user_id` and the `agent_id`.
* **Recall memory** sends the `query`, the `user_id`, the `agent_id`, the `mode` and the `limit`.
* The **credential check** sends one request with no user content (`GET /memory/stats`).

Every request carries your Recallic API key in the `X-API-Key` header. When `user_id` is left empty, the plugin uses
the user id that Dify passes with the tool call (an opaque Dify end-user or account id).

The content you store is whatever your app passes to the tool, so it may include personal data your users tell the
app. It is stored on your Recallic server, under your control.

## What the plugin does not do

* It sends nothing to the plugin's author (Recallic) or to any third party: no analytics, telemetry or tracking.
* It does not call any LLM or other external API.
* It does not write logs or keep any data itself. Between calls it holds nothing; the URL and API key are stored by
  Dify as provider credentials (the API key as a secret field).

## Retention and deletion

Memories are kept on your Recallic server until you delete them. Recallic's HTTP API lets the server's operator
export a user's memories (`GET /memory/export`), delete a single memory (`DELETE /memory/{id}`, which returns a
deletion receipt) or clear all of a user's data (`POST /internal/clear`, admin key). End users should ask the operator
of the Dify app they use, who controls that Recallic server.

## Your server's own policy

Data handling on the Recallic server (where it runs, backups, access) is decided by whoever operates it. See the
[Recallic repository](https://github.com/Recallic/Recallic) for how the server stores data.

## Questions

[hello@recallic.com](mailto:hello@recallic.com)

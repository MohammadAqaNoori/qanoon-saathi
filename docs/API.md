# API reference

Generated from the running app (`/api/docs` serves the interactive version in development). All routes expect `Authorization: Bearer <access token>` unless marked public in the README's security section.


## admin

| Method | Path |
|---|---|
| GET | `/api/admin/answers` |
| POST | `/api/admin/answers/{mid}/review` |
| GET | `/api/admin/audit` |
| GET | `/api/admin/laws` |
| POST | `/api/admin/laws/commit` |
| POST | `/api/admin/laws/preview` |
| PATCH | `/api/admin/laws/{aid}` |
| GET | `/api/admin/lawyers` |
| POST | `/api/admin/lawyers/{uid}/decision` |
| GET | `/api/admin/stats` |
| GET | `/api/admin/users` |
| PATCH | `/api/admin/users/{uid}` |

## auth

| Method | Path |
|---|---|
| POST | `/api/auth/change-password` |
| POST | `/api/auth/forgot-password` |
| POST | `/api/auth/login` |
| POST | `/api/auth/logout` |
| GET | `/api/auth/me` |
| PATCH | `/api/auth/me` |
| POST | `/api/auth/refresh` |
| POST | `/api/auth/register` |
| POST | `/api/auth/resend-verification` |
| POST | `/api/auth/reset-password` |
| POST | `/api/auth/verify-email` |

## cases

| Method | Path |
|---|---|
| GET | `/api/cases` |
| POST | `/api/cases` |
| GET | `/api/cases/calendar` |
| DELETE | `/api/cases/{case_id}` |
| GET | `/api/cases/{case_id}` |
| PATCH | `/api/cases/{case_id}` |
| POST | `/api/cases/{case_id}/files` |
| DELETE | `/api/cases/{case_id}/files/{fid}` |
| GET | `/api/cases/{case_id}/files/{fid}` |
| POST | `/api/cases/{case_id}/hearings` |
| DELETE | `/api/cases/{case_id}/hearings/{hid}` |
| PATCH | `/api/cases/{case_id}/hearings/{hid}` |
| POST | `/api/cases/{case_id}/shares` |
| DELETE | `/api/cases/{case_id}/shares/{share_id}` |

## chat

| Method | Path |
|---|---|
| GET | `/api/chats` |
| POST | `/api/chats` |
| POST | `/api/chats/messages/{mid}/flag` |
| POST | `/api/chats/messages/{mid}/rating` |
| DELETE | `/api/chats/{cid}` |
| GET | `/api/chats/{cid}` |
| PATCH | `/api/chats/{cid}` |
| POST | `/api/chats/{cid}/messages` |

## complaints

| Method | Path |
|---|---|
| GET | `/api/complaints` |
| POST | `/api/complaints` |
| GET | `/api/complaints/catalog` |
| POST | `/api/complaints/guide` |
| DELETE | `/api/complaints/{cid}` |
| GET | `/api/complaints/{cid}` |
| PATCH | `/api/complaints/{cid}/steps` |

## documents

| Method | Path |
|---|---|
| GET | `/api/documents` |
| POST | `/api/documents/analyze` |
| POST | `/api/documents/clause` |
| POST | `/api/documents/generate` |
| GET | `/api/documents/templates` |
| DELETE | `/api/documents/{doc_id}` |
| GET | `/api/documents/{doc_id}` |
| PUT | `/api/documents/{doc_id}` |
| GET | `/api/documents/{doc_id}/export` |

## judgments

| Method | Path |
|---|---|
| POST | `/api/admin/judgments` |
| POST | `/api/admin/judgments/extract` |
| DELETE | `/api/admin/judgments/{jid}` |
| PUT | `/api/admin/judgments/{jid}` |
| GET | `/api/folders` |
| POST | `/api/folders` |
| DELETE | `/api/folders/{fid}` |
| GET | `/api/folders/{fid}` |
| POST | `/api/folders/{fid}/items` |
| DELETE | `/api/folders/{fid}/items/{iid}` |
| PATCH | `/api/folders/{fid}/items/{iid}` |
| GET | `/api/judgments` |
| GET | `/api/judgments/filters` |
| GET | `/api/judgments/{jid}` |
| GET | `/api/laws/sections/{section_id}/judgments` |

## laws

| Method | Path |
|---|---|
| GET | `/api/laws/acts` |
| GET | `/api/laws/acts/{act_id}` |
| GET | `/api/laws/bookmarks` |
| POST | `/api/laws/bookmarks` |
| DELETE | `/api/laws/bookmarks/{bookmark_id}` |
| PATCH | `/api/laws/bookmarks/{bookmark_id}` |
| GET | `/api/laws/search` |
| GET | `/api/laws/sections/{section_id}` |

## lawyers

| Method | Path |
|---|---|
| GET | `/api/appointments` |
| POST | `/api/appointments` |
| PATCH | `/api/appointments/{appt_id}` |
| POST | `/api/appointments/{appt_id}/review` |
| GET | `/api/lawyer/profile` |
| PUT | `/api/lawyer/profile` |
| GET | `/api/lawyer/slots` |
| POST | `/api/lawyer/slots` |
| DELETE | `/api/lawyer/slots/{slot_id}` |
| GET | `/api/lawyers` |
| GET | `/api/lawyers/{lawyer_id}` |
| GET | `/api/notifications` |
| POST | `/api/notifications/read-all` |
| POST | `/api/notifications/{nid}/read` |

## other

| Method | Path |
|---|---|
| GET | `/api/health` |

## rights

| Method | Path |
|---|---|
| GET | `/api/rights/glossary` |
| GET | `/api/rights/guides` |
| GET | `/api/rights/guides/{slug}` |
| POST | `/api/rights/guides/{slug}/read` |
| GET | `/api/rights/progress` |
| GET | `/api/rights/quiz` |
| POST | `/api/rights/quiz/submit` |
| GET | `/api/rights/scenarios` |
| POST | `/api/rights/scenarios/{sid}/choose` |
| GET | `/api/rights/today` |
| GET | `/api/rights/topics` |

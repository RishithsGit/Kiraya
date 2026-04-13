# Kiraya - Campus Marketplace

Kiraya is a full-stack Django marketplace built for a college or campus community. It gives students a single place to buy, sell, rent, and discover items such as books, electronics, furniture, hostel essentials, and giveaways.

The project focuses on the complete marketplace experience:

- user registration and login
- listing creation and editing
- category-based browsing and search
- wishlist saving
- direct buyer-seller messaging
- password reset and profile management
- admin management through Django admin
- REST API endpoints for item and dashboard data

Kiraya is built with Django, MySQL, Bootstrap 5, jQuery, and AJAX, with Django REST Framework powering API endpoints and Pillow handling uploaded images.

## Project Goal

The purpose of Kiraya is to solve a very practical campus problem: students often need to exchange useful items quickly, affordably, and locally. Generic marketplaces are noisy and not optimized for a college environment. Kiraya narrows the scope to a campus community and provides a cleaner, trust-oriented experience.

Examples of use cases:

- a student sells previous-semester textbooks
- someone rents out a chair, table, or induction stove
- a hostel resident gives away unused items for free
- a buyer saves listings to a wishlist before deciding
- buyers and sellers communicate directly about availability

## Core Features

### 1. Authentication and User Accounts

Kiraya includes a custom user-facing authentication flow on top of Django's auth system:

- user registration with validation
- login with optional "remember me"
- logout
- profile editing
- password change
- forgot-password flow with reset links

Django's built-in authentication framework provides the foundation, while custom forms and views shape the UI and behavior for this project.

### 2. Marketplace Listings

Users can create and manage listings with fields such as:

- title
- description
- price
- listing type: sell, rent, or free
- condition
- category
- location
- one or more images

Listings can be edited, updated, or deleted by their seller. The app also tracks status and view count so users can monitor listing activity.

### 3. Categories, Search, and Filtering

The marketplace supports browsing by category and searching by text. Users can also filter by:

- category
- listing type
- minimum price
- maximum price
- sort order

This makes the app much more usable once the number of listings grows.

### 4. Wishlist

Logged-in users can save interesting listings to a wishlist without leaving the current page. This is handled asynchronously so the interaction feels immediate.

### 5. Messaging and Conversation Threads

Users can message a seller directly from a listing page. Once a message exists, both sides can continue the conversation through the dashboard conversation view.

This includes:

- sending the first message from a listing
- opening conversation threads from the dashboard
- replying to a message
- unread message counting
- marking messages as read when a thread is opened

### 6. Password Reset

The app supports a working forgot-password flow:

- user enters their email
- the app generates a password reset link
- a reset email is sent
- the user can set a new password through the reset form

In debug mode, the project also supports development-friendly reset link preview behavior, which helps during local testing.

### 7. Dashboard

The dashboard acts as the user control center. It summarizes:

- total listings
- active listings
- sold or rented listings
- wishlist count
- total listing views
- unread messages
- active conversation threads

### 8. Django Admin

The project includes Django admin support for managing data such as:

- categories
- items
- item images
- user profiles
- wishlists
- messages

This makes it easier to moderate content and maintain the marketplace.

### 9. REST API

Kiraya also exposes API endpoints using Django REST Framework for:

- item listing
- item detail
- item create/update/delete
- category listing
- dashboard statistics

This allows the project to support future frontend extensions, mobile clients, or integrations.

## How The Tech Stack Is Used

The line "Built with Django, MySQL, Bootstrap 5, jQuery, and AJAX" is not just a label. Each technology has a clear role in the project.

### Django

Django is the main backend framework and the core of the application.

It is used for:

- project configuration and routing
- models and database mapping through the ORM
- HTML rendering with Django templates
- authentication and authorization
- form handling and validation
- media handling for uploaded images
- admin interface
- password reset token generation
- REST API support through Django REST Framework

In this project, Django handles both server-rendered pages and backend business logic. That includes listing CRUD, profile handling, message persistence, wishlist toggling, and password reset flows.

Key Django files in this project:

- `kiraya/settings.py`: project configuration, security, database, email, static/media settings
- `kiraya/urls.py`: top-level route configuration
- `marketplace/models.py`: database models like `Item`, `Category`, `Message`, `WishList`, and `UserProfile`
- `marketplace/views.py`: page views, AJAX handlers, and password-reset logic
- `marketplace/forms.py`: registration, login, profile, and item forms
- `marketplace/admin.py`: admin registrations

### MySQL

MySQL is the relational database used to store application data persistently.

It stores:

- user-linked profile data
- categories
- item records
- image metadata
- wishlists
- message history
- listing status and views

Django's ORM communicates with MySQL through `mysqlclient`. This gives the project the convenience of Django models with the reliability of a relational database backend.

Examples of why MySQL is useful here:

- item-to-category relationships
- item-to-seller relationships
- sender/receiver relationships in messages
- unique wishlist constraints
- structured filtering and ordering

### Bootstrap 5

Bootstrap 5 provides the layout foundation and many UI building blocks for the frontend.

It is used for:

- responsive grid layouts
- buttons
- forms
- spacing utilities
- cards and panels
- alerts
- navbar and page structure

Rather than building everything from scratch, Bootstrap helps the project stay responsive across desktop and mobile while keeping development fast.

You can see Bootstrap-style classes throughout the templates, especially in:

- `marketplace/templates/marketplace/base.html`
- `marketplace/templates/marketplace/login.html`
- `marketplace/templates/marketplace/dashboard.html`
- `marketplace/templates/marketplace/item_detail.html`

### jQuery

jQuery is used for lightweight frontend interactivity and AJAX requests.

In this project, jQuery helps with:

- click handlers
- keyboard event handling
- DOM updates
- smooth UI toggles
- sending asynchronous requests to backend endpoints

It keeps the JavaScript layer simple and practical for a server-rendered Django application.

Examples in this project include:

- toggling wishlist state
- sending messages from the item page
- live search suggestions
- small dynamic UI behaviors

### AJAX

AJAX is used whenever the app needs to update part of the page without performing a full page reload.

In Kiraya, AJAX is used for:

- wishlist add/remove
- sending the initial listing message
- live search suggestions
- fetching dashboard stats from the API

This improves user experience because actions feel faster and more interactive.

For example:

- clicking wishlist does not reload the item page
- typing in the search bar can show suggestions in real time
- sending a message from a listing feels immediate

## Architecture Overview

Kiraya follows a standard Django app structure with a single main application named `marketplace`.

### Request Flow

The typical request flow looks like this:

1. the browser requests a page or AJAX endpoint
2. Django routes the request through `urls.py`
3. the relevant view in `views.py` handles logic
4. data is fetched or updated through models
5. Django returns either a rendered HTML template, a redirect, or a JSON response

### Data Model Summary

Main models used in the project:

- `Category`: item grouping such as books, electronics, furniture
- `UserProfile`: extended user information like phone, hostel, bio, avatar
- `Item`: the main marketplace listing
- `ItemImage`: supports multiple images per item
- `WishList`: connects users to saved items
- `Message`: stores buyer-seller communication for a specific item

These models make the domain structure clear and relational.

## Project Structure

```text
kiraya/
|-- kiraya/
|   |-- __init__.py
|   |-- settings.py
|   |-- urls.py
|   `-- wsgi.py
|-- marketplace/
|   |-- management/
|   |   `-- commands/
|   |       |-- cleanup_categories.py
|   |       `-- seed_data.py
|   |-- migrations/
|   |-- templates/
|   |   `-- marketplace/
|   |       |-- base.html
|   |       |-- dashboard.html
|   |       |-- home.html
|   |       |-- item_detail.html
|   |       |-- item_form.html
|   |       |-- item_list.html
|   |       |-- login.html
|   |       |-- password_reset.html
|   |       |-- password_reset_confirm.html
|   |       |-- profile.html
|   |       |-- public_profile.html
|   |       `-- register.html
|   |-- admin.py
|   |-- apps.py
|   |-- forms.py
|   |-- models.py
|   |-- serializers.py
|   |-- tests.py
|   |-- urls.py
|   |-- validators.py
|   `-- views.py
|-- media/
|-- .env.example
|-- manage.py
|-- README.md
`-- requirements.txt
```

## Setup Guide

### Prerequisites

Install the following first:

- Python 3.10 or newer
- MySQL 8.0 or newer
- pip

### 1. Create and activate a virtual environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 2. Install dependencies

```powershell
pip install -r requirements.txt
```

Current Python dependencies:

- Django 4.2.13
- djangorestframework 3.15.1
- mysqlclient 2.2.4
- Pillow 10.3.0

### 3. Create the MySQL database

Run this in MySQL:

```sql
CREATE DATABASE kiraya_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. Configure environment variables

The project supports loading values from a local `.env` file automatically.

Use `.env.example` as your template:

```env
DJANGO_SECRET_KEY=replace-with-a-long-random-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1,testserver

DB_NAME=kiraya_db
DB_USER=root
DB_PASSWORD=replace-with-your-mysql-password
DB_HOST=localhost
DB_PORT=3306
```

Optional email-related variables:

```env
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=noreply@kiraya.local
EMAIL_HOST=localhost
EMAIL_PORT=587
EMAIL_HOST_USER=
EMAIL_HOST_PASSWORD=
EMAIL_USE_TLS=True
```

Important:

- keep real secrets in `.env`, not in committed files
- `.env.example` is only a template
- `DJANGO_SECRET_KEY` is required
- `DB_PASSWORD` is required

### 5. Run migrations

```powershell
python manage.py migrate
```

### 6. Load seed data if needed

```powershell
python manage.py seed_data
```

This command creates sample categories and demo marketplace records for development/testing.

### 7. Create a superuser

```powershell
python manage.py createsuperuser
```

### 8. Start the development server

```powershell
python manage.py runserver
```

Open:

- app: `http://127.0.0.1:8000/`
- admin: `http://127.0.0.1:8000/admin/`

## Main Pages

| URL | Purpose |
|---|---|
| `/` | Home page with featured items, recent items, and category summaries |
| `/browse/` | Searchable and filterable listing page |
| `/item/<id>/` | Listing detail page |
| `/item/new/` | Create a new listing |
| `/item/<id>/edit/` | Edit an existing listing |
| `/dashboard/` | User dashboard with stats, wishlist, and conversations |
| `/profile/` | Profile edit page |
| `/register/` | Registration page |
| `/login/` | Login page |
| `/password-reset/` | Forgot password page |
| `/admin/` | Django admin panel |

## REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/items/` | List active items |
| `POST` | `/api/items/` | Create an item as an authenticated user |
| `GET` | `/api/items/<id>/` | Retrieve one item |
| `PUT` / `PATCH` | `/api/items/<id>/` | Update an item |
| `DELETE` | `/api/items/<id>/` | Delete an item |
| `GET` | `/api/categories/` | List categories |
| `GET` | `/api/dashboard/stats/` | Return stats for the logged-in user |

Example:

```bash
curl http://127.0.0.1:8000/api/items/
curl http://127.0.0.1:8000/api/items/?q=laptop
curl http://127.0.0.1:8000/api/items/?category=electronics
curl http://127.0.0.1:8000/api/items/?type=rent
```

## Security and Validation Highlights

The project includes several practical security and validation choices:

- required environment variables for secrets
- password validation through Django validators plus a custom validator
- CSRF protection on forms and AJAX requests
- login-protected actions for item management, wishlist, messaging, and profile features
- ownership checks before editing or deleting listings
- protection against self-messaging
- secure password reset tokens

## Testing

Run the test suite with:

```powershell
python manage.py test
```

Run framework checks with:

```powershell
python manage.py check
```

Current tests cover important interaction flows such as:

- wishlist toggling
- sending messages
- replying through conversation threads
- password reset flow

## Future Improvements

Some natural next steps for the project could be:

- pagination for large numbers of listings
- stronger moderation and reporting tools
- notification system for messages and wishlist changes
- richer seller reputation or verification features
- deployment configuration for production email and static/media hosting
- a React or mobile frontend consuming the REST API

## Troubleshooting

### `mysqlclient` installation issues on Windows

If `mysqlclient` fails to install, one fallback is:

```powershell
pip install pymysql
```

Then configure PyMySQL as a temporary compatibility option in Django if needed.

### Images are not showing

Check:

- `MEDIA_URL`
- `MEDIA_ROOT`
- that the `media/` folder exists
- that `DEBUG=True` in development

### Static files are missing

In development, ensure `DEBUG=True`.

For production-style collection:

```powershell
python manage.py collectstatic
```

### Password reset email does not arrive locally

For local development, use:

```env
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

That prints the reset email to the console instead of needing a real SMTP server.

## Summary

Kiraya is a practical campus marketplace built with a classic full-stack Django architecture. Django provides the backend structure and auth system, MySQL stores relational marketplace data, Bootstrap 5 shapes the responsive UI, and jQuery plus AJAX make important interactions faster and smoother without requiring a full frontend framework.

It is a strong example of how to build a feature-rich CRUD marketplace with server-rendered pages, asynchronous interactions, and API support in one coherent project.

## Author and Usage Notice

This project was made by [jitnkumarapu](https://github.com/jitnkumarapu).

Please ask for permission before cloning this repository and using it as your own work.

"""
This module provides Contacts related API endpoints
Endpoints and their purposes:

    | Method | Endpoint               | Purpose              |
    |--------|------------------------|----------------------|
    | GET    | `/contacts/item/{id}`  | Get contact          |
    | PUT    | `/contacts/item/{id}`  | Update contact       |
    | DELETE | `/contacts/item/{id}`  | Delete contact       |
    | POST   | `/contacts/bulk`       | Bulk add             |
    | DELETE | `/contacts/bulk`       | Bulk delete          |
    | GET    | `/contacts/list`       | Get all contacts     |
    | POST   | `/contacts/create`     | Create new contact   |
"""

# Copyright (C) 2026 Yukthi Systems Private Limited

# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License version 3
# as published by the Free Software Foundation.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.

# You should have received a copy of the GNU General Public License
# version 3 along with this program. If not, see
# <https://www.gnu.org/licenses/>.


from src.utils.base.libraries import (
    JSONResponse,
    APIRouter,
    logging,
    status
)
from src.database import PostgresDep, admin_db, create_contact, edit_contact, delete_contact, get_one_contact, get_contacts, contact_exists, simple_email_search, create_bulk_contacts, search_organization_contacts
from src.utils.models import Contact
from src.main import CurrentUser


# Router
router = APIRouter()


# Create Single Contact
@router.post("/create", response_class=JSONResponse, tags=["Contacts"], summary="Create a single new contact")
async def create_new_contact(data: Contact, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Create a single new contact
    :param data: Contact data
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        await create_contact(
            db_session=PgDB,
            user_id=user["user_id"],
            organization_id=user["organization_id"],
            contact_email=data.email,
            contact_name=data.name,
            contact_phone=data.phone,
            contact_notes=data.notes
        )

        return JSONResponse(
            content={"message": "Contact created successfully"},
            status_code=status.HTTP_201_CREATED
        )
    except Exception as e:
        logging.error(f"Failed to create contact: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to create contact: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Edit Single Contact
@router.put("/item/{contact_id}", response_class=JSONResponse, tags=["Contacts"], summary="Edit a single contact")
async def edit_single_contact(contact_id: int, data: Contact, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Create a single new contact
    :param contact_id: Contact ID
    :param data: Contact data
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        await edit_contact(
            db_session=PgDB,
            user_id=user["user_id"],
            contact_id=contact_id,
            contact_email=data.email,
            contact_name=data.name,
            contact_phone=data.phone,
            contact_notes=data.notes
        )

        return JSONResponse(
            content={"message": "Contact updated successfully"},
            status_code=status.HTTP_200_OK
        )

    except Exception as e:
        logging.error(f"Failed to update contact: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to update contact: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Delete Single Contact
@router.delete("/item/{contact_id}", response_class=JSONResponse, tags=["Contacts"], summary="Delete a single contact")
async def delete_single_contact(contact_id: int, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Delete a single contact
    :param contact_id: Contact ID
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        await delete_contact(
            db_session=PgDB,
            user_id=user["user_id"],
            contact_id=contact_id
        )

        return JSONResponse(
            content={"message": "Contact deleted successfully"},
            status_code=status.HTTP_200_OK
        )
    except Exception as e:
        logging.error(f"Failed to delete contact: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to delete contact: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Bulk Add Contacts
@router.post("/bulk", response_class=JSONResponse, tags=["Contacts"], summary="Bulk add contacts")
async def bulk_add_contacts(data: list[Contact], user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Bulk add contacts
    :param data: List of contact data
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        await create_bulk_contacts(
            db_session=PgDB,
            user_id=user["user_id"],
            organization_id=user["organization_id"],
            contacts=[{
                "contact_email": contact.email,
                "contact_name": contact.name,
                "contact_phone": contact.phone,
                "contact_notes": contact.notes
            } for contact in data]
        )

        return JSONResponse(
            content={"message": "Contacts created successfully"},
            status_code=status.HTTP_201_CREATED
        )

    except Exception as e:
        logging.error(f"Failed to create contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to create contacts: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Bulk Delete Contacts
@router.delete("/bulk", response_class=JSONResponse, tags=["Contacts"], summary="Bulk delete contacts")
async def bulk_delete_contacts(data: list[int], user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Bulk delete contacts
    :param data: List of contact IDs
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        for contact_id in data:
            await delete_contact(
                db_session=PgDB,
                user_id=user["user_id"],
                contact_id=contact_id
            )

        return JSONResponse(
            content={"message": "Contacts deleted successfully"},
            status_code=status.HTTP_200_OK
        )
    except Exception as e:
        logging.error(f"Failed to delete contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to delete contacts: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Get Single Contact
@router.get("/item/{contact_id}", response_class=JSONResponse, tags=["Contacts"], summary="Get a single contact")
async def get_single_contact(contact_id: int, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Get a single contact
    :param contact_id: Contact ID
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the contact data
    """
    try:
        contact = await get_one_contact(
            db_session=PgDB,
            contact_id=contact_id,
            user_id=user["user_id"]
        )

        return JSONResponse(
            content={"message": "Contact retrieved successfully", "contact": contact},
            status_code=status.HTTP_200_OK
        )
    except Exception as e:
        logging.error(f"Failed to get contact: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to get contact: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Get Paginated Contacts
@router.get("/list", response_class=JSONResponse, tags=["Contacts"], summary="Get all contacts")
async def get_all_contacts(page: int, page_size: int, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Get all contacts
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the list of contacts
    """
    contacts = await get_contacts(
        db_session=PgDB,
        user_id=user["user_id"],
        current_page=page,
        page_size=page_size
    )

    return JSONResponse(
        content=contacts,
        status_code=status.HTTP_200_OK
    )


# Check if Contact Exists
@router.get("/exists/{email}", response_class=JSONResponse, tags=["Contacts"], summary="Check if contact exists")
async def check_contact_exists(email: str, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Check if a contact exists
    :param email: Email of the contact
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the status of the operation
    """
    try:
        exists = await contact_exists(
            db_session=PgDB,
            user_id=user["user_id"],
            contact_email=email
        )

        return JSONResponse(
            content={"message": "Contact exists" if exists else "Contact does not exist"},
            status_code=status.HTTP_200_OK
        )

    except Exception as e:
        logging.error(f"Failed to check contact existence: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to check contact existence: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Simple Email Search for the drop down effect while typing the email
@router.get("/search", response_class=JSONResponse, tags=["Contacts"], summary="Search for contacts by email")
async def search_contacts(partial_email: str, user: CurrentUser, PgDB: PostgresDep) -> JSONResponse:
    """Search for contacts by email
    :param partial_email: Partial email to search for
    :param user: Current user
    :param PgDB: Postgres database connection
    :return: JSON response with the list of matching contacts
    """
    try:
        contacts = await simple_email_search(
            db_session=PgDB,
            user_id=user["user_id"],
            partial_email_string=partial_email
        )

        return JSONResponse(
            content={"message": "Contacts retrieved successfully", "contacts": contacts},
            status_code=status.HTTP_200_OK
        )

    except Exception as e:
        logging.error(f"Failed to search contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": f"Failed to search contacts: {str(e)}"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )


# Search the people of the user's organization
@router.get("/organization", response_class=JSONResponse, tags=["Contacts"], summary="Search the users of your organization")
async def search_organization(user: CurrentUser, query: str = "", page: int = 1, page_size: int = 25) -> JSONResponse:
    """Search the users of the current user's organization by name or email
    :param user: Current user (the organization is always taken from their session)
    :param query: Part of a name or email (empty: everyone)
    :param page: Page number, from 1
    :param page_size: Users per page (at most 50)
    :return: JSON response with the list of matching users
    """
    try:
        async with admin_db.get_connection() as admin_db_session:
            result = await search_organization_contacts(
                admin_db_session=admin_db_session,
                user_email=user["user_email"],
                organization_id=user["organization_id"],
                query=query,
                page=max(page, 1),
                page_size=min(max(page_size, 1), 50)
            )

        return JSONResponse(
            content=result,
            status_code=status.HTTP_200_OK
        )

    except Exception as e:
        logging.error(f"Failed to search organization contacts: {str(e)}", exc_info=True)
        return JSONResponse(
            content={"message": "Failed to search organization contacts"},
            status_code=status.HTTP_424_FAILED_DEPENDENCY
        )

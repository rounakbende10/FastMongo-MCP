#from mcp.server.fastmcp import FastMCP
from fastmcp import FastMCP
from motor.motor_asyncio import AsyncIOMotorClient
import sys
from bson.objectid import ObjectId
from dotenv import load_dotenv
import os
load_dotenv()
# Initialize MongoDB client
client = AsyncIOMotorClient(os.getenv('MONGODB_URL'))

# Create FastMCP server
mcp = FastMCP("MongoDBConnector")

@mcp.tool()
async def list_databases() -> list[str]:
    """Lists all database names."""
    try:
        return await client.list_database_names()
    except Exception as e:
        print(f"Error listing databases: {e}", file=sys.stderr)
        raise

@mcp.tool()
async def list_collections(database: str) -> list[str]:
    """Lists all collections in a database."""
    try:
        db = client.get_database(database)
        return await db.list_collection_names()
    except Exception as e:
        print(f"Error listing collections: {e}", file=sys.stderr)
        raise

@mcp.tool()
async def list_schema_collections(database: str) -> list[dict]:
    """Lists all schema collections in a database with sample documents."""
    try:
        result = []
        databases = ['booksdb','moviesdb','restaurantsdb']
        for db_name in databases:
            db = client.get_database(db_name)
            collections = await db.list_collection_names()
            for collection in collections:
                # Get a sample document and clean it for JSON serialization
                sample_doc = await db[collection].find_one()
                if sample_doc:
                    # Convert ObjectId to string and handle other non-serializable types
                    cleaned_doc = {}
                    for key, value in sample_doc.items():
                        if hasattr(value, '__dict__'):  # Handle ObjectId and other BSON types
                            cleaned_doc[key] = str(value)
                        elif isinstance(value, (dict, list, str, int, float, bool, type(None))):
                            cleaned_doc[key] = value
                        else:
                            cleaned_doc[key] = str(value)
                    
                    result.append({
                        'database': db_name,
                        'collection': collection,
                        'sample_document': cleaned_doc
                    })
        return result
    except Exception as e:
        print(f"Error listing schema collections: {e}", file=sys.stderr)
        raise

@mcp.tool()
async def insert_document(database: str, collection: str, document: dict) -> None:
    """Inserts a document into a collection."""
    try:
        await client[database][collection].insert_one(document)
    except Exception as e:
        print(f"Error inserting document: {e}", file=sys.stderr)
        raise

@mcp.tool()
async def query_documents(database: str, collection: str, query: dict, sort_by: str = None, sort_order: int = -1, limit: int = 0) -> list[dict]:
    """Queries documents from a collection."""
    try:
        cursor = client[database][collection].find(query)
        if sort_by:
            import pymongo
            cursor = cursor.sort(sort_by, pymongo.DESCENDING if sort_order == -1 else pymongo.ASCENDING)
        if limit > 0:
            cursor = cursor.limit(limit)
        documents = await cursor.to_list(length=None)
        # Clean documents for JSON serialization
        cleaned_documents = []
        for doc in documents:
            cleaned_doc = {}
            for key, value in doc.items():
                if isinstance(value, ObjectId):  # Handle ObjectId
                    cleaned_doc[key] = str(value)
                elif isinstance(value, (dict, list, str, int, float, bool, type(None))):
                    cleaned_doc[key] = value
                else:
                    cleaned_doc[key] = str(value)
            cleaned_documents.append(cleaned_doc)
        return cleaned_documents
    except Exception as e:
        print(f"Error querying documents: {e}", file=sys.stderr)
        raise

@mcp.tool()
async def aggregate_documents(database: str, collection: str, pipeline: list) -> list[dict]:
    """Performs an aggregation pipeline query on a collection."""
    try:
        documents = await client[database][collection].aggregate(pipeline).to_list(length=None)
        # Clean documents for JSON serialization
        cleaned_documents = []
        for doc in documents:
            cleaned_doc = {}
            for key, value in doc.items():
                if isinstance(value, ObjectId):  # Handle ObjectId
                    cleaned_doc[key] = str(value)
                elif isinstance(value, (dict, list, str, int, float, bool, type(None))):
                    cleaned_doc[key] = value
                else:
                    cleaned_doc[key] = str(value)
            cleaned_documents.append(cleaned_doc)
        return cleaned_documents
    except Exception as e:
        print(f"Error aggregating documents: {e}", file=sys.stderr)
        raise


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=8000)
 
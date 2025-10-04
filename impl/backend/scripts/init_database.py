#!/usr/bin/env python
"""Database initialization script."""
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.models.database import Base, engine, init_db
from src.models.db_models import ConversationHistory, TelecomEntity, SchemaMetadata
from src.utils.logger import logger


def create_tables():
    """Create all database tables."""
    logger.info("Creating database tables...")
    
    try:
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
        
        # Verify tables were created
        from sqlalchemy import inspect
        inspector = inspect(engine)
        tables = inspector.get_table_names()
        
        logger.info(f"Created tables: {', '.join(tables)}")
        
        expected_tables = ['conversation_history', 'telecom_entities', 'schema_metadata']
        missing_tables = [t for t in expected_tables if t not in tables]
        
        if missing_tables:
            logger.warning(f"Missing tables: {', '.join(missing_tables)}")
        else:
            logger.info("All expected tables created successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to create tables: {str(e)}")
        return False


def load_initial_schema_metadata():
    """Load initial schema metadata for sample telecom database."""
    from sqlalchemy.orm import Session
    from src.models.database import SessionLocal
    
    logger.info("Loading initial schema metadata...")
    
    db: Session = SessionLocal()
    
    try:
        # Define sample schema for telecom database
        schema_entries = [
            {
                "id": "customers_customer_id",
                "table_name": "customers",
                "column_name": "customer_id",
                "data_type": "string",
                "sample_values": ["CUST001", "CUST002", "CUST003"],
                "description": "Unique customer identifier"
            },
            {
                "id": "customers_device_model",
                "table_name": "customers",
                "column_name": "device_model",
                "data_type": "string",
                "sample_values": ["iPhone 16", "Samsung Galaxy S24", "Google Pixel 8"],
                "description": "Mobile device model name"
            },
            {
                "id": "customers_network_type",
                "table_name": "customers",
                "column_name": "network_type",
                "data_type": "string",
                "sample_values": ["5G", "LTE", "4G"],
                "description": "Network technology type"
            },
            {
                "id": "customers_region",
                "table_name": "customers",
                "column_name": "region",
                "data_type": "string",
                "sample_values": ["California", "Texas", "New York", "Florida"],
                "description": "Geographic region"
            },
            {
                "id": "customers_plan_type",
                "table_name": "customers",
                "column_name": "plan_type",
                "data_type": "string",
                "sample_values": ["Postpaid", "Prepaid", "Unlimited"],
                "description": "Customer plan type"
            },
            {
                "id": "customers_customer_status",
                "table_name": "customers",
                "column_name": "customer_status",
                "data_type": "string",
                "sample_values": ["Active", "Churned", "Suspended"],
                "description": "Customer account status"
            }
        ]
        
        # Insert schema metadata
        for entry in schema_entries:
            existing = db.query(SchemaMetadata).filter(
                SchemaMetadata.id == entry["id"]
            ).first()
            
            if not existing:
                schema_meta = SchemaMetadata(
                    id=entry["id"],
                    table_name=entry["table_name"],
                    column_name=entry["column_name"],
                    data_type=entry["data_type"],
                    sample_values=entry["sample_values"],
                    description=entry["description"]
                )
                db.add(schema_meta)
        
        db.commit()
        logger.info(f"Loaded {len(schema_entries)} schema metadata entries")
        
        return True
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to load schema metadata: {str(e)}")
        return False
    finally:
        db.close()


def main():
    """Main initialization function."""
    logger.info("=" * 60)
    logger.info("Starting database initialization")
    logger.info("=" * 60)
    
    # Create tables
    if not create_tables():
        logger.error("Database initialization failed")
        sys.exit(1)
    
    # Load initial schema metadata
    if not load_initial_schema_metadata():
        logger.warning("Schema metadata loading had issues, but continuing...")
    
    logger.info("=" * 60)
    logger.info("Database initialization complete")
    logger.info("=" * 60)
    logger.info("")
    logger.info("Next steps:")
    logger.info("  1. Run 'python scripts/load_dictionary.py' to load telecom entities")
    logger.info("  2. Run './run_server.sh' to start the API server")
    logger.info("")


if __name__ == "__main__":
    main()

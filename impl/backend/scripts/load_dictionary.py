#!/usr/bin/env python
"""Load telecom entity dictionary from JSON into database."""
import sys
import os
import json

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from sqlalchemy.orm import Session
from src.models.database import SessionLocal
from src.models.db_models import TelecomEntity
from src.utils.logger import logger


def load_dictionary_from_json(json_path: str) -> bool:
    """Load telecom entities from JSON file into database.
    
    Args:
        json_path: Path to JSON file containing entity mappings
        
    Returns:
        True if successful, False otherwise
    """
    logger.info(f"Loading telecom dictionary from: {json_path}")
    
    # Check if file exists
    if not os.path.exists(json_path):
        logger.error(f"Dictionary file not found: {json_path}")
        return False
    
    # Load JSON data
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            entities_data = json.load(f)
        
        logger.info(f"Loaded {len(entities_data)} entities from JSON")
        
    except json.JSONDecodeError as e:
        logger.error(f"Invalid JSON in dictionary file: {str(e)}")
        return False
    except Exception as e:
        logger.error(f"Failed to read dictionary file: {str(e)}")
        return False
    
    # Insert into database
    db: Session = SessionLocal()
    
    try:
        inserted_count = 0
        updated_count = 0
        
        for entity_data in entities_data:
            # Check if entity already exists
            existing = db.query(TelecomEntity).filter(
                TelecomEntity.id == entity_data["id"]
            ).first()
            
            if existing:
                # Update existing entity
                existing.term = entity_data["term"]
                existing.category = entity_data["category"]
                existing.schema_column = entity_data["schema_column"]
                existing.variations = entity_data["variations"]
                existing.match_type = entity_data["match_type"]
                updated_count += 1
            else:
                # Insert new entity
                entity = TelecomEntity(
                    id=entity_data["id"],
                    term=entity_data["term"],
                    category=entity_data["category"],
                    schema_column=entity_data["schema_column"],
                    variations=entity_data["variations"],
                    match_type=entity_data["match_type"]
                )
                db.add(entity)
                inserted_count += 1
        
        db.commit()
        
        logger.info(f"Successfully loaded telecom dictionary:")
        logger.info(f"  - Inserted: {inserted_count} entities")
        logger.info(f"  - Updated: {updated_count} entities")
        logger.info(f"  - Total: {inserted_count + updated_count} entities")
        
        return True
        
    except Exception as e:
        db.rollback()
        logger.error(f"Failed to load dictionary into database: {str(e)}")
        return False
    finally:
        db.close()


def verify_dictionary_loaded() -> bool:
    """Verify that dictionary was loaded successfully.
    
    Returns:
        True if verification passed
    """
    logger.info("Verifying dictionary loading...")
    
    db: Session = SessionLocal()
    
    try:
        # Count total entities
        total = db.query(TelecomEntity).count()
        logger.info(f"Total entities in database: {total}")
        
        # Count by category
        categories = db.query(TelecomEntity.category).distinct().all()
        categories = [c[0] for c in categories]
        
        logger.info(f"Categories: {', '.join(categories)}")
        
        for category in categories:
            count = db.query(TelecomEntity).filter(
                TelecomEntity.category == category
            ).count()
            logger.info(f"  - {category}: {count} entities")
        
        # Sample entities
        sample_entities = db.query(TelecomEntity).limit(5).all()
        logger.info("Sample entities:")
        for entity in sample_entities:
            logger.info(f"  - {entity.term} ({entity.category}): {len(entity.variations)} variations")
        
        return total > 0
        
    except Exception as e:
        logger.error(f"Verification failed: {str(e)}")
        return False
    finally:
        db.close()


def main():
    """Main loading function."""
    logger.info("=" * 60)
    logger.info("Loading Telecom Entity Dictionary")
    logger.info("=" * 60)
    
    # Determine dictionary file path
    script_dir = os.path.dirname(__file__)
    json_path = os.path.join(script_dir, '..', 'data', 'telecom_dictionary.json')
    json_path = os.path.abspath(json_path)
    
    # Load dictionary
    if not load_dictionary_from_json(json_path):
        logger.error("Failed to load dictionary")
        sys.exit(1)
    
    # Verify loading
    if not verify_dictionary_loaded():
        logger.warning("Verification had issues")
    
    logger.info("=" * 60)
    logger.info("Dictionary loading complete")
    logger.info("=" * 60)
    logger.info("")
    logger.info("The telecom entity dictionary is now ready for use.")
    logger.info("Run './run_server.sh' to start the API server.")
    logger.info("")


if __name__ == "__main__":
    main()

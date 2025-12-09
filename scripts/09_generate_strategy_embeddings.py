"""
Generate embeddings for different strategies.

Usage:
    # Generate for one strategy
    python scripts/09_generate_strategy_embeddings.py --strategy genres_only
    
    # Generate for all strategies
    python scripts/09_generate_strategy_embeddings.py --all
    
    # List available strategies
    python scripts/09_generate_strategy_embeddings.py --list

Available strategies:
    - full: Complete embedding with all semantic fields
    - genres_only: Embedding based purely on genre information
    - plot_only: Embedding based purely on plot/story
    - people: Embedding based on director and cast
    - metadata: Title, genres, year - no plot
    - genres_decade: Genre and era clustering
    - director_genres: Auteur style clustering
"""
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import argparse
from src.embeddings.generator import (
    generate_embeddings, 
    generate_all_embeddings,
    list_available_strategies
)
from src.data.preprocessor import EMBEDDING_STRATEGIES


def main():
    parser = argparse.ArgumentParser(
        description="Generate embeddings with different strategies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument(
        "--strategy", "-s",
        type=str,
        choices=list(EMBEDDING_STRATEGIES.keys()),
        help="Embedding strategy to use"
    )
    parser.add_argument(
        "--all", "-a",
        action="store_true",
        help="Generate embeddings for ALL strategies"
    )
    parser.add_argument(
        "--list", "-l",
        action="store_true",
        help="List available strategies"
    )
    
    args = parser.parse_args()
    
    if args.list:
        print("\n📋 Available Embedding Strategies:\n")
        strategies = list_available_strategies()
        for key, info in strategies.items():
            print(f"  {key}:")
            print(f"    Name: {info['name']}")
            print(f"    Description: {info['description']}")
            print(f"    Fields: {info['fields']}")
            print()
        return
    
    if args.all:
        print("🚀 Generating embeddings for ALL strategies...")
        results = generate_all_embeddings()
        print(f"\n✅ Generated {len(results)} embedding sets:")
        for strategy, emb in results.items():
            print(f"   - {strategy}: {emb.shape}")
        return
    
    if args.strategy:
        print(f"🚀 Generating embeddings with strategy: {args.strategy}")
        embeddings = generate_embeddings(strategy=args.strategy)
        print(f"\n✅ Done! Shape: {embeddings.shape}")
        return
    
    # Default: show help
    parser.print_help()


if __name__ == "__main__":
    main()

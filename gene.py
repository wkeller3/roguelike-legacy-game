# gene.py
import random
from copy import deepcopy


class Gene:
    """A base class for all inheritable attributes."""

    def __init__(self, gene_id, name, gene_type):
        self.gene_id = gene_id
        self.name = name
        self.gene_type = gene_type


class StatGene(Gene):
    """A gene that represents a numerical stat."""

    def __init__(self, gene_id, name, gene_type, value, min_value, max_value):
        super().__init__(gene_id, name, gene_type)
        self.value = value
        self.min_value = min_value
        self.max_value = max_value


class TraitGene(Gene):
    """A gene that represents a descriptive trait with passive effects."""

    def __init__(self, gene_id, name, gene_type, description, effects):
        super().__init__(gene_id, name, gene_type)
        self.description = description
        self.effects = effects  # This will be a dictionary, e.g., {"damage_bonus": 0.1}


class CosmeticGene(Gene):
    """A gene for visual features like hair or eye color."""

    def __init__(self, gene_id, name, gene_type, value):
        super().__init__(gene_id, name, gene_type)
        self.value = value


def genome_to_dict(genome):
    """Converts a genome to plain data for saving."""
    data = {}
    for gene_id, gene in genome.items():
        if isinstance(gene, TraitGene):
            data[gene_id] = {"trait": True}
        else:
            data[gene_id] = getattr(gene, "value", None)
    return data


def genome_from_dict(data, gene_templates):
    """Rebuilds a genome from saved data."""
    genome = {}
    for gene_id, val in data.items():
        tmpl = gene_templates.get(gene_id)
        if isinstance(tmpl, StatGene):
            genome[gene_id] = StatGene(
                gene_id, tmpl.name, "stat", int(val), tmpl.min_value, tmpl.max_value
            )
        elif isinstance(tmpl, TraitGene) and isinstance(val, dict):
            genome[gene_id] = TraitGene(
                gene_id, tmpl.name, "trait", tmpl.description, deepcopy(tmpl.effects)
            )
    return genome


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def breed_genomes(
    parent_a_genome, parent_b_genome, gene_templates, mutation_chance=0.05
):
    """
    Combine two genomes (dict of gene_id -> Gene instances) into a child's genome.
    - StatGenes: child gets average (rounded) +/- small random mutation
    - TraitGenes: each trait present in either parent has ~60% base inherit chance
      plus a small chance of spontaneous mutation (gain/lose).
    Returns dict of gene_id -> Gene (StatGene/TraitGene/CosmeticGene).
    gene_templates should be the template dict (provides min/max and metadata)
    """
    child = {}

    for gene_id, tmpl in gene_templates.items():
        if isinstance(tmpl, StatGene):
            a = parent_a_genome.get(gene_id)
            b = parent_b_genome.get(gene_id)
            # fallback to template min if missing
            a_val = a.value if isinstance(a, StatGene) else tmpl.min_value
            b_val = b.value if isinstance(b, StatGene) else tmpl.min_value
            avg = round((a_val + b_val) / 2)
            # small mutation
            if random.random() < mutation_chance:
                avg += random.choice([-1, 1])
            avg = clamp(avg, tmpl.min_value, tmpl.max_value)
            child[gene_id] = StatGene(
                gene_id, tmpl.name, "stat", avg, tmpl.min_value, tmpl.max_value
            )

        elif isinstance(tmpl, TraitGene):
            a_has = gene_id in parent_a_genome
            b_has = gene_id in parent_b_genome
            inherit_prob = 0.6 if (a_has or b_has) else 0.02  # rare spontaneous
            if random.random() < inherit_prob:
                # copy trait effects/description from template
                child[gene_id] = TraitGene(
                    gene_id,
                    tmpl.name,
                    "trait",
                    tmpl.description,
                    deepcopy(tmpl.effects),
                )
            else:
                # trait not inherited
                pass

        elif isinstance(tmpl, CosmeticGene):
            # simple: inherit one parent's cosmetic value, allow mutation
            a = parent_a_genome.get(gene_id)
            b = parent_b_genome.get(gene_id)
            chosen = (
                a.value
                if isinstance(a, CosmeticGene)
                else (b.value if isinstance(b, CosmeticGene) else tmpl.value)
            )
            if random.random() < mutation_chance:
                # small random tweak - depends on cosmetic domain; we'll leave it generic
                chosen = chosen  # keep same by default
            child[gene_id] = CosmeticGene(gene_id, tmpl.name, "cosmetic", chosen)

    return child

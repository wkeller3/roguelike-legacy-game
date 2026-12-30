# gene.py
import random
from copy import deepcopy


class Gene:
    """A base class for all inheritable attributes."""

    def __init__(self, gene_id, name, gene_type):
        self.gene_id = gene_id
        self.name = name
        self.gene_type = gene_type


MIN_ALLELE = 1
MAX_ALLELE = 10


def random_split(value):
    """Splits a stat into two uneven alleles, so founders' children differ."""
    low, high = max(MIN_ALLELE, value - MAX_ALLELE), min(MAX_ALLELE, value - MIN_ALLELE)
    if low > high:  # Outside the breedable range, e.g. a weak enemy's stat of 1
        return (value // 2, value - value // 2)
    first = random.randint(low, high)
    return (first, value - first)


class StatGene(Gene):
    """A numerical stat: the sum of one allele from each parent."""

    def __init__(
        self, gene_id, name, gene_type, value, min_value, max_value, alleles=None
    ):
        super().__init__(gene_id, name, gene_type)
        self.alleles = tuple(alleles) if alleles else random_split(value)
        self.min_value = min_value
        self.max_value = max_value

    @property
    def value(self):
        return sum(self.alleles)

    @value.setter
    def value(self, new_value):
        self.alleles = random_split(new_value)


class TraitGene(Gene):
    """
    A trait with one or two copies. Dominant traits show with one copy;
    recessive traits need two, and are only carried otherwise.
    """

    def __init__(
        self, gene_id, name, gene_type, description, effects, dominant=True, copies=1
    ):
        super().__init__(gene_id, name, gene_type)
        self.description = description
        self.effects = effects  # A dictionary, e.g. {"life_steal": 0.2}
        self.dominant = dominant
        self.copies = copies

    @property
    def is_expressed(self):
        return self.dominant or self.copies == 2


class CosmeticGene(Gene):
    """A gene for visual features like hair or eye color."""

    def __init__(self, gene_id, name, gene_type, value):
        super().__init__(gene_id, name, gene_type)
        self.value = value


def make_stat(template, alleles):
    """Creates a stat gene from its template and two alleles."""
    return StatGene(
        template.gene_id,
        template.name,
        "stat",
        None,
        template.min_value,
        template.max_value,
        alleles=alleles,
    )


def make_trait(template, copies):
    """Creates a trait gene from its template."""
    return TraitGene(
        template.gene_id,
        template.name,
        "trait",
        template.description,
        deepcopy(template.effects),
        template.dominant,
        copies,
    )


def genome_to_dict(genome):
    """Converts a genome to plain data for saving."""
    data = {}
    for gene_id, gene in genome.items():
        if isinstance(gene, StatGene):
            data[gene_id] = list(gene.alleles)
        elif isinstance(gene, TraitGene):
            data[gene_id] = {"copies": gene.copies}
        else:
            data[gene_id] = getattr(gene, "value", None)
    return data


def genome_from_dict(data, gene_templates):
    """Rebuilds a genome from saved data."""
    genome = {}
    for gene_id, val in data.items():
        tmpl = gene_templates.get(gene_id)
        if isinstance(tmpl, StatGene):
            # Older saves stored a plain number instead of two alleles
            alleles = val if isinstance(val, list) else random_split(int(val))
            genome[gene_id] = make_stat(tmpl, alleles)
        elif isinstance(tmpl, TraitGene) and isinstance(val, dict):
            genome[gene_id] = make_trait(tmpl, val.get("copies", 1))
    return genome


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _inherited_allele(parent_genome, template, mutation_chance):
    """Picks one of a parent's two alleles, which may mutate by 1 or 2."""
    gene = parent_genome.get(template.gene_id)
    allele = random.choice(gene.alleles) if gene else MIN_ALLELE
    if random.random() < mutation_chance:
        allele += random.choice([-2, -1, 1, 2])
    return clamp(allele, MIN_ALLELE, MAX_ALLELE)


def _passes_trait(parent_genome, gene_id, mutation_chance):
    """A parent with two copies always passes a trait; one copy, half the time."""
    gene = parent_genome.get(gene_id)
    chance = gene.copies / 2 if gene else mutation_chance
    return random.random() < chance


def breed_genomes(
    parent_a_genome,
    parent_b_genome,
    gene_templates,
    mutation_chance,
    trait_mutation_chance,
):
    """Combines two genomes into a child's: one allele per gene from each parent."""
    child = {}
    parents = (parent_a_genome, parent_b_genome)

    for gene_id, tmpl in gene_templates.items():
        if isinstance(tmpl, StatGene):
            alleles = [_inherited_allele(p, tmpl, mutation_chance) for p in parents]
            child[gene_id] = make_stat(tmpl, alleles)

        elif isinstance(tmpl, TraitGene):
            copies = sum(
                _passes_trait(p, gene_id, trait_mutation_chance) for p in parents
            )
            if copies:
                child[gene_id] = make_trait(tmpl, copies)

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

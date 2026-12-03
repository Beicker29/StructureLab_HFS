"""Input and result models (ANSI/AISC 360-22, LRFD). Units: N, mm, MPa, kN, kN*m.

Axes and signs of ETABS (docs/axes.md): axis 1 along the member, axis 2 vertical in the section (AISC y), axis 3 horizontal
(AISC x), with 1 = 2 x 3. P > 0 is tension; M3 > 0 compresses the +2 face and M2 > 0 the +3 face; shears count by magnitude.
Names keep both symbols: Mx_3 is the moment about x (axis 3), Lx_3 the unbraced length for buckling about it.
"""
from enum import Enum
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    computed_field,
    model_validator,
)

# JSON numbers only: bool and numeric strings are not engineering magnitudes.
FiniteNumber = Annotated[float, Field(strict=True, allow_inf_nan=False)]
PositiveNumber = Annotated[FiniteNumber, Field(gt=0)]
NonNegativeNumber = Annotated[FiniteNumber, Field(ge=0)]
PositiveCount = Annotated[int, Field(strict=True, gt=0)]
NonBlankString = Annotated[str, Field(strict=True, pattern=r"\S")]


class InputModel(BaseModel):
    """One policy for cases, nested objects and normalized section records.

    Revalidation prevents model_copy/model_construct or later mutations from
    bypassing the engine boundary. These Pydantic escape hatches are not trusted
    input APIs. Output models deliberately do not inherit this policy.
    """

    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, validate_default=True,
        revalidate_instances="always",
    )


def unique_json_object(pairs):
    """Reject duplicate keys before a JSON decoder loses the first value.

    Used by the CLI when reading JSON input.
    """
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Campo JSON duplicado {key!r}; indique un único valor por campo.")
        result[key] = value
    return result


class Material(InputModel):
    name: str | None = Field(None, description="Name in src/structurelab_hfs/data/Materiales.xlsx; a JSON input gives only the name")
    Fy: PositiveNumber = Field(..., description="Specified minimum yield stress (MPa)")
    Fu: PositiveNumber | None = Field(None, description="Specified minimum tensile strength (MPa); required for tension (D2-2)")
    E: PositiveNumber = Field(200000.0, description="Modulus of elasticity (MPa); Chapter E defines 200000")
    Ry: PositiveNumber | None = Field(None, description="Expected to specified yield stress ratio, AISC 341-22 Table A3.2")
    Rt: PositiveNumber | None = Field(None, description="Expected to specified tensile strength ratio, AISC 341-22 Table A3.2")

    @model_validator(mode="after")
    def fu_not_below_fy(self):
        if self.Fu is not None and self.Fu < self.Fy:
            raise ValueError("Fu no puede ser menor que Fy.")
        return self


class Lengths(InputModel):
    Lx_3: PositiveNumber = Field(..., description="Unbraced length for buckling about x, axis 3 (mm)")
    Ly_2: PositiveNumber = Field(..., description="Unbraced length for buckling about y, axis 2 (mm)")
    Lz_1: PositiveNumber = Field(..., description="Unbraced length for torsional buckling about z, axis 1 (mm)")


class Factors(InputModel):
    Kx_3: PositiveNumber = Field(1.0, description="Effective length factor about x, axis 3 (E2)")
    Ky_2: PositiveNumber = Field(1.0, description="Effective length factor about y, axis 2 (E2)")
    Kz_1: PositiveNumber = Field(1.0, description="Effective length factor for torsion, axis 1 (E4)")
    xa_3: NonNegativeNumber = Field(0.0, description="Lateral bracing offset from the shear center along x, axis 3 (mm), E4(e)")
    ya_2: NonNegativeNumber = Field(0.0, description="Lateral bracing offset from the shear center along y, axis 2 (mm), E4(d)")


class SingleAngleE5Basis(InputModel):
    """Facts required by S22 E5; the program cannot infer them from the section."""
    configuration: Literal["a", "b"] = Field(..., description="E5(a) individual/planar-truss member; E5(b) box/space-truss web member")
    connected_leg: Literal["long", "short"] = Field(..., description="Leg through which the load is applied (equal legs: either)")
    L: PositiveNumber = Field(..., description="Member length between work points at truss chord centerlines (mm)")
    loaded_at_ends_through_same_leg: StrictBool = Field(..., description="E5(1)")
    welded_or_two_bolts_min: StrictBool = Field(..., description="E5(2)")
    no_intermediate_transverse_loads: StrictBool = Field(..., description="E5(3)")


class DoubleAngleE6Basis(InputModel):
    """Built-up double angle data required by S22 E6 (supplied by the user)."""
    connectors: Literal["snug_tight", "welded", "pretensioned"] = Field(
        ..., description="Intermediate connectors: snug-tight bolts (E6-1), welded or pretensioned Class A/B bolts (E6-2)")
    a: PositiveNumber = Field(..., description="Distance between intermediate connectors (mm)")
    end_connection_welded_or_pretensioned: StrictBool = Field(
        ..., description="E6.1: end connection welded or with pretensioned bolts, Class A or B faying surfaces")


class TensionBasis(InputModel):
    """Net section data for Chapter D, supplied by the user (not computed by the program): An, or An/Ag in a design."""
    An: PositiveNumber | None = Field(None, description="Net area per B4.3b (mm2); An = Ag for members without holes")
    An_Ag: PositiveNumber | None = Field(
        None, le=1, description="Net to gross area ratio: An = (An/Ag)·Ag of each shape; the way to give An in a design")
    U: PositiveNumber = Field(..., le=1, description="Shear lag factor per Table D3.1 (0 < U <= 1)")

    @model_validator(mode="after")
    def one_net_area(self):
        if (self.An is None) == (self.An_Ag is None):
            raise ValueError("tension: indique An (mm²) o An_Ag (relación An/Ag), uno solo.")
        return self


class CbFromMoments(InputModel):
    """The moments of F1-1 that gave Cb, written by the ETABS import (|M3| of the diagram of one combination)."""
    Mmax: PositiveNumber = Field(..., description="Largest |M| of the unbraced segment (kN*m)")
    MA: NonNegativeNumber = Field(..., description="|M| at its quarter point (kN*m)")
    MB: NonNegativeNumber = Field(..., description="|M| at its center (kN*m)")
    MC: NonNegativeNumber = Field(..., description="|M| at its three-quarter point (kN*m)")
    segment_start: NonNegativeNumber = Field(..., description="Start of the unbraced segment, from station 0 (m)")
    segment_end: NonNegativeNumber = Field(..., description="End of the unbraced segment (m)")


class FlexureBasis(InputModel):
    """Member data for Chapter F (supplied by the user)."""
    Cb: PositiveNumber = Field(1.0, description="LTB modification factor (F1); 1.0 when not given (lower bound of F1-1)")
    tension_flange_holes: StrictBool | None = Field(
        None, description="F13.1: bolt holes in the tension flange (I-shapes and channels, major axis); must be declared")
    Afn: PositiveNumber | None = Field(None, description="Net area of the tension flange (mm2), when it has holes")
    lateral_torsional_restraint: Literal["none", "at_max_moment", "continuous"] | None = Field(
        None, description="Single angles (F10): lateral-torsional restraint along the length")
    tension_cb_amplification: StrictBool = Field(
        False, description="H1.2: multiply Cb by sqrt(1 + Pr/Pey) when axial tension acts with flexure "
                           "(doubly symmetric members only)")
    Cb_F1_1: CbFromMoments | None = Field(None, description="Moments of F1-1 behind Cb, written by the ETABS import")

    @model_validator(mode="after")
    def holes_need_net_area(self):
        if self.tension_flange_holes and self.Afn is None:
            raise ValueError("tension_flange_holes = true requiere Afn.")
        if self.tension_flange_holes is False and self.Afn is not None:
            raise ValueError("Afn solo corresponde a un ala traccionada con agujeros.")
        return self


class ShearBasis(InputModel):
    """Member data for Chapter G (supplied by the user)."""
    Lv: PositiveNumber | None = Field(
        None, description="Round HSS (G5-2a): distance from maximum to zero shear force (mm); "
                          "without it only G5-2b is used (lower bound)")
    panel: Literal["interior", "end"] | None = Field(
        None, description="Web with transverse stiffeners: panel this combination checks, interior (G2.2) or end (G2.3)")


class StiffenerPlates(InputModel):
    b: PositiveNumber = Field(..., description="Width of each stiffener plate, from the web face (mm)")
    t: PositiveNumber = Field(..., description="Thickness of the stiffener plates (mm)")
    arrangement: Literal["pair", "single"] = Field(..., description="A plate on each side of the web, or on one side only")


class EndStiffener(StiffenerPlates):
    e: PositiveNumber = Field(..., description="G2.3: distance from the inside face of the end stiffener to the end of the beam (mm)")


class TransverseStiffeners(StiffenerPlates):
    """Intermediate transverse stiffeners of an I-shape or channel web (G2.1(b)(2), G2.2, G2.3, G2.4), uniform spacing."""
    a: PositiveNumber = Field(..., description="Clear distance between transverse stiffeners (mm)")
    material: Material = Field(..., description="Steel of the stiffeners: a JSON input gives the name in Materiales.xlsx")
    end: EndStiffener | None = Field(None, description="End (bearing) stiffener, required by an end panel with tension field (G2.3)")


class AngleHeel(InputModel):
    """Side of the centroid where the heel of an angle lies; the long leg is parallel to axis 2, the short leg to axis 3.

    Double angles: axis_2 is the side of the back (the legs parallel to axis 3); axis_3 does not apply.
    """
    axis_2: Literal["+", "-"] = Field(..., description="Heel (double angles: back) on the + or - side of axis 2")
    axis_3: Literal["+", "-"] | None = Field(None, description="Single angles: heel on the + or - side of axis 3")


class Concrete(InputModel):
    fc: PositiveNumber = Field(..., description="Specified compressive strength f'c (MPa)")
    wc: PositiveNumber = Field(..., ge=1500, le=2500, description="Weight of concrete per unit volume (kg/m3), I2.1b")
    lightweight: StrictBool = Field(..., description="Lightweight concrete: f'c limit of I1.3(a); must be declared")


class ReinforcingBar(InputModel):
    area: PositiveNumber = Field(..., description="Bar area (mm2)")
    db: PositiveNumber = Field(..., description="Nominal bar diameter (mm)")
    x: FiniteNumber = Field(..., description="Bar center from the section centroid, along x (mm)")
    y: FiniteNumber = Field(..., description="Bar center from the section centroid, along y (mm)")


class TransverseReinforcement(InputModel):
    db: PositiveNumber = Field(..., description="Tie or hoop bar diameter (mm)")
    spacing: PositiveNumber = Field(..., description="Center-to-center spacing (mm)")


class EncasedBasis(InputModel):
    """Encased W-shape (I2.1, I3.3): concrete outline, bars and the flexural method of I3.3a."""
    H: PositiveNumber = Field(..., description="Concrete depth, parallel to the web of the steel shape (mm)")
    B: PositiveNumber = Field(..., description="Concrete width, parallel to the flanges of the steel shape (mm)")
    Fysr: PositiveNumber = Field(..., description="Specified minimum yield stress of the reinforcing bars (MPa)")
    bars: list[ReinforcingBar] = Field(..., min_length=1, description="Continuous longitudinal bars")
    transverse: TransverseReinforcement
    flexure_method: Literal["steel", "composite"] = Field(
        "steel", description="I3.3a(2) plastic on the steel section, or I3.3a(3) plastic on the composite section")
    anchors_provided: StrictBool = Field(False, description="I3.3a(3): steel anchors provided along the member")


class FilledBars(InputModel):
    """Longitudinal bars inside a filled member (I2.2a(c), I3.4a(c))."""
    Fysr: PositiveNumber = Field(..., description="Specified minimum yield stress of the reinforcing bars (MPa)")
    bars: list[ReinforcingBar] = Field(..., min_length=1)
    transverse: TransverseReinforcement


class AnchorDetailing(InputModel):
    """Detailing of the anchors of a composite beam (I8.2d)."""
    longitudinal_spacing: PositiveNumber = Field(..., description="I8.2d(d), (e): center-to-center spacing along the beam (mm)")
    transverse_spacing: PositiveNumber | None = Field(
        None, description="I8.2d(d): center-to-center spacing across the beam; required with more than one stud per rib (mm)")
    lateral_cover: PositiveNumber | None = Field(
        None, description="I8.2d(b): lateral concrete cover perpendicular to the shear; required without a formed steel deck (mm)")
    free_edge: StrictBool = Field(..., description="I8.2d(c): the slab has a free edge in the direction of the shear")
    free_edge_distance: PositiveNumber | None = Field(
        None, description="I8.2d(c): anchor center to that free edge; required with free_edge (mm)")
    distribution: Literal["uniform", "design_documents"] = Field(
        ..., description="I8.2d(a): uniform between maximum and zero moment, or as specified on the design documents")


class StudAnchors(InputModel):
    count: PositiveCount = Field(..., description="Studs between the point of maximum moment and the point of zero moment")
    d: PositiveNumber = Field(..., description="Shank diameter dsa (mm)")
    Fu: PositiveNumber = Field(..., description="Specified minimum tensile strength of the stud (MPa)")
    length: PositiveNumber = Field(..., description="Length after installation, base to top of the head (mm)")
    per_rib: PositiveCount = Field(1, description="Studs in one deck rib (deck perpendicular to the beam)")
    over_web: StrictBool = Field(..., description="I8.1: welded to the flange directly over the web")
    detailing: AnchorDetailing | None = None


class ChannelAnchors(InputModel):
    count: PositiveCount = Field(..., description="Channels between the point of maximum moment and the point of zero moment")
    la: PositiveNumber = Field(..., description="Channel length (mm)")
    tf: PositiveNumber = Field(..., description="Channel flange thickness (mm)")
    tw: PositiveNumber = Field(..., description="Channel web thickness (mm)")
    detailing: AnchorDetailing | None = None


class FormedDeck(InputModel):
    orientation: Literal["perpendicular", "parallel"] = Field(..., description="Deck ribs relative to the steel beam")
    hr: PositiveNumber = Field(..., description="Nominal rib height (mm)")
    wr: PositiveNumber = Field(..., description="Average width of the concrete rib or haunch (mm)")
    emid_ht_at_least_50: StrictBool | None = Field(
        None, description="I8.2a: emid-ht >= 50 mm; required with the deck perpendicular to the beam")


class CompositeBeamBasis(InputModel):
    """Composite beam with steel anchors (I3.2, I8.2). The slab is on the +2 face: Mx_3 > 0 is positive flexure."""
    span: PositiveNumber = Field(..., description="Beam span, center-to-center of supports (mm)")
    left_beam_spacing: PositiveNumber | None = Field(None, description="Distance to the adjacent beam on the left (mm)")
    left_edge_distance: PositiveNumber | None = Field(None, description="Distance to the slab edge on the left (mm)")
    right_beam_spacing: PositiveNumber | None = Field(None, description="Distance to the adjacent beam on the right (mm)")
    right_edge_distance: PositiveNumber | None = Field(None, description="Distance to the slab edge on the right (mm)")
    tc: PositiveNumber = Field(..., description="Concrete thickness above the deck, or of the solid slab (mm)")
    deck: FormedDeck | None = None
    studs: StudAnchors | None = None
    channels: ChannelAnchors | None = None
    shored: StrictBool = Field(..., description="I3.1b: temporary shores; without them a case with condition = construction is required")

    @model_validator(mode="after")
    def one_limit_per_side(self):
        for side in ("left", "right"):
            given = [getattr(self, f"{side}_beam_spacing"), getattr(self, f"{side}_edge_distance")]
            if sum(v is not None for v in given) != 1:
                raise ValueError(f"Indique {side}_beam_spacing o {side}_edge_distance (solo uno).")
        return self


class PlateShearWall(InputModel):
    """Filled composite plate shear wall, planar and rectangular, with flange (closure) plates (I1.6, Fig. C-I1.4(a))."""
    length: PositiveNumber = Field(..., description="Wall length, in the direction of in-plane bending and shear (mm)")
    tsc: PositiveNumber = Field(..., description="Wall thickness tsc (mm)")
    t: PositiveNumber = Field(..., description="Thickness of each steel plate (mm)")
    tf: PositiveNumber = Field(..., description="Thickness of each flange (closure) plate (mm); I1.6 requires them")
    b: PositiveNumber = Field(..., description="I1-4: largest clear distance between rows of steel anchors or ties (mm)")
    st: PositiveNumber = Field(..., description="I1-5: largest clear spacing of the ties (mm)")
    dtie: PositiveNumber = Field(..., description="I1-6: effective diameter of the tie bar (mm)")
    allow_slender_plates: StrictBool = Field(
        False, description="Beyond I1-4, use Commentary C-I1-1 and C-I1-2 instead of failing the limit")


class ComponentAnchor(InputModel):
    """One anchor of a composite component (I8.3), with its required strengths for this load combination."""
    type: Literal["stud", "channel"]
    Qrv: NonNegativeNumber = Field(0.0, description="Required shear strength of one anchor (kN)")
    Qrt: NonNegativeNumber = Field(0.0, description="Required tensile strength of one anchor (kN)")
    spacing: PositiveNumber = Field(..., description="Center-to-center spacing of the anchors (mm)")
    d: PositiveNumber | None = Field(None, description="Stud: shank diameter (mm)")
    Fu: PositiveNumber | None = Field(None, description="Stud: specified minimum tensile strength (MPa)")
    height: PositiveNumber | None = Field(None, description="Stud: installed height, base to top of the head (mm)")
    head_diameter: PositiveNumber | None = Field(None, description="Stud: head diameter (mm); required with tension")
    edge_distance: PositiveNumber | None = Field(
        None, description="Stud: anchor center to the free edge, perpendicular to the height (mm); omit if there is no free edge")
    breakout_in_shear: StrictBool | None = Field(None, description="Stud: concrete breakout in shear is an applicable limit state")
    reinforcement_shear: PositiveNumber | None = Field(
        None, description="Stud: nominal strength of the anchor reinforcement in shear, per ACI 318 (kN)")
    reinforcement_tension: PositiveNumber | None = Field(
        None, description="Stud: nominal strength of the anchor reinforcement in tension, per ACI 318 (kN)")
    base_thickness: PositiveNumber | None = Field(None, description="Stud, I8.1: thickness of the base metal (mm)")
    over_web: StrictBool = Field(False, description="Stud, I8.1: welded to a flange directly over a web")
    solid_slab: StrictBool = Field(False, description="Stud, I8.1: used solely for shear transfer in a solid slab")
    la: PositiveNumber | None = Field(None, description="Channel: length (mm)")
    tf: PositiveNumber | None = Field(None, description="Channel: flange thickness (mm)")
    tw: PositiveNumber | None = Field(None, description="Channel: web thickness (mm)")

    @model_validator(mode="after")
    def data_of_the_declared_type(self):
        if not (self.Qrv or self.Qrt):
            raise ValueError("El anclaje requiere Qrv o Qrt.")
        needed = (("d", "Fu", "height", "breakout_in_shear", "base_thickness") if self.type == "stud" else ("la", "tf", "tw"))
        missing = [name for name in needed if getattr(self, name) is None]
        if missing:
            raise ValueError(f"Anclaje {self.type}: faltan {', '.join(missing)}.")
        return self


class BoxSection(InputModel):
    """Welded box filled with concrete: sharp corners, b and h as clear distances (Design Guide 6, Section 2.5)."""
    B: PositiveNumber = Field(..., description="Outside width (mm)")
    H: PositiveNumber = Field(..., description="Outside depth (mm)")
    t: PositiveNumber = Field(..., description="Plate thickness (mm)")


class SecondOrderBasis(InputModel):
    """First-order results of one load combination, amplified with Appendix 8.1 (B1, B2); replaces P and Mx_3 or My_2."""
    axis: Literal["x_3", "y_2"] = Field(..., description="Bending axis of Mnt and Mlt")
    Mnt: NonNegativeNumber = Field(0.0, description="First-order moment, structure restrained against translation (kN*m)")
    Mlt: NonNegativeNumber = Field(0.0, description="First-order moment due to lateral translation only (kN*m)")
    Pnt: FiniteNumber = Field(0.0, description="First-order axial force, no translation (kN), tension positive")
    Plt: FiniteNumber = Field(0.0, description="First-order axial force due to lateral translation (kN), tension positive")
    M1_M2: FiniteNumber | None = Field(
        None, description="A-8-4: M1/M2, positive in reverse curvature; omit with transverse load between supports (Cm = 1)")
    Lc1: PositiveNumber | None = Field(None, description="A-8-5: effective length without translation (mm); default KL")
    Pstory: PositiveNumber = Field(..., description="Total vertical load supported by the story (kN)")
    Pmf: NonNegativeNumber = Field(..., description="Vertical load in moment-frame columns of the story (kN); 0 if braced")
    H: PositiveNumber = Field(..., description="Story shear that produces the drift (kN)")
    L: PositiveNumber = Field(..., description="Story height (mm)")
    drift: PositiveNumber = Field(..., description="First-order interstory drift with the stiffness of the analysis (mm)")


class CShapedWall(InputModel):
    """C-shaped SpeedCore wall of one plate thickness (Design Guide 38, A.2). Not a standard."""
    L: PositiveNumber = Field(..., description="Web wall length, outside to outside of the flange walls (mm)")
    W: PositiveNumber = Field(..., description="Flange wall length, including the web wall thickness (mm)")
    tsc_w: PositiveNumber = Field(..., description="Web wall thickness (mm)")
    tsc_f: PositiveNumber = Field(..., description="Flange wall thickness (mm)")
    tp: PositiveNumber = Field(..., description="Plate thickness (mm)")
    b: PositiveNumber = Field(..., description="I1-4: largest clear distance between rows of ties (mm)")
    st: PositiveNumber = Field(..., description="I1.6b: tie spacing (mm)")
    dtie: PositiveNumber = Field(..., description="I1-6: effective diameter of the tie bar (mm)")
    web_side: Literal["+3", "-3"] = Field(..., description="Side of axis 3 where the web wall lies; the flange tips point the other way")


class CouplingBeam(InputModel):
    """Concrete-filled built-up box coupling beam (Design Guide 38, 2.3 and A.3). Not a standard."""
    b: PositiveNumber = Field(..., description="Outside width (mm)")
    h: PositiveNumber = Field(..., description="Outside depth (mm)")
    tf: PositiveNumber = Field(..., description="Flange plate thickness (mm)")
    tw: PositiveNumber = Field(..., description="Web plate thickness (mm)")


class VentHoles(InputModel):
    """Vent holes of a wall under fire (Design Guide 38, 6.3.5). Not a standard."""
    s1: PositiveNumber = Field(..., description="Horizontal spacing (mm)")
    s2: PositiveNumber = Field(..., description="Vertical spacing (mm)")
    diameter: PositiveNumber = Field(..., description="Hole diameter (mm)")
    dry_thickness: PositiveNumber = Field(..., description="Dry concrete thickness Tdc of maximum vapor generation (mm)")
    heating_time: PositiveNumber = Field(..., description="Heating duration tdc for that thickness (s)")
    water_content: PositiveNumber = Field(..., le=1, description="Concrete water content by volume, as a fraction")
    water_density: PositiveNumber = Field(..., description="Water density (kg/m3)")


class WallFire(InputModel):
    """Optional reviews of a planar wall under fire: Design Guide 38, Chapter 6, not a standard. The strength is A-4-12 (case.fire)."""
    required_rating_hours: PositiveNumber | None = Field(None, description="Required fire resistance: Equation 6-5 of the guide (h)")
    vent: VentHoles | None = None

    @model_validator(mode="after")
    def some_review(self):
        if self.required_rating_hours is None and self.vent is None:
            raise ValueError("composite.fire requiere required_rating_hours o vent (Guía 38, Capítulo 6).")
        return self


class ConcreteLayer(InputModel):
    """One layer of the concrete of a wall or coupling beam, from the plate towards mid-thickness, with uniform temperature."""
    thickness: PositiveNumber = Field(..., description="Thickness (mm)")
    T: float = Field(..., ge=20, lt=1200, description="Temperature (deg C)")


class FireBasis(InputModel):
    """Temperatures of a fire case (Appendix 4, 4.2.4d), from the user's heat transfer analysis (4.2.2), in deg C. Each material
    has its own."""

    steel_temperature: float = Field(..., ge=20, lt=1200, description="Steel temperature, uniform; -2 flange in composite beams")
    concrete_temperature: float | None = Field(None, ge=20, lt=1200, description="Uniform concrete temperature")
    concrete_layers: list[ConcreteLayer] | None = Field(
        None, min_length=1, description="Walls and coupling beams: profile from the plate to mid-thickness; adds up to half the concrete"
    )
    web_layers: list[ConcreteLayer] | None = Field(
        None, min_length=1, description="C-shaped walls: profile of the web, adds up to tsc_w/2 - tp"
    )
    flange_layers: list[ConcreteLayer] | None = Field(
        None, min_length=1, description="C-shaped walls: profile of the flanges, adds up to tsc_f/2 - tp"
    )
    bar_temperature: float | None = Field(None, ge=20, lt=1200, description="Temperature of the longitudinal bars")

    @model_validator(mode="after")
    def one_concrete_description(self):
        panels = self.web_layers is not None or self.flange_layers is not None
        if panels and (self.web_layers is None or self.flange_layers is None):
            raise ValueError("Un muro en C por capas requiere web_layers y flange_layers.")
        if sum((self.concrete_temperature is not None, self.concrete_layers is not None, panels)) > 1:
            raise ValueError(
                "Indique una sola descripción del concreto: concrete_temperature, concrete_layers o web_layers con flange_layers."
            )
        return self


class CompositeBasis(InputModel):
    """Chapter I: the member type is declared, never deduced from the section."""
    kind: Literal["filled", "encased", "beam", "wall", "c_wall", "coupling_beam"]
    concrete: Concrete
    interaction: Literal["H1", "I5", "M2", "M2S"] | None = Field(
        None,
        description="Omitted, the rule of I5: H1.1 for encased and compact filled members; I5-1a/b for noncompact or slender filled "
        "members in compression with flexure about one axis, otherwise H1.1. It may be set to H1.1, I5-1 or Commentary I5 "
        "Method 2 (M2, M2S). Walls use I5(c)",
    )
    encased: EncasedBasis | None = None
    filled: FilledBars | None = None
    beam: CompositeBeamBasis | None = None
    wall: PlateShearWall | None = None
    anchor: ComponentAnchor | None = None
    box: BoxSection | None = None
    c_wall: CShapedWall | None = None
    coupling_beam: CouplingBeam | None = None
    fire: WallFire | None = None
    second_order: SecondOrderBasis | None = None
    biaxial_shape_factor: StrictBool = Field(
        False, description="M2S with flexure about two axes: Design Guide 6 Equations 2-2a/b instead of C-I5-1")
    flexural_member: StrictBool | None = Field(
        None, description="I3.3a(e), I3.4a(d): the member is a beam, so it must be tension controlled when |P| < 0.10Pn")

    pour_height: PositiveNumber | None = Field(
        None, description="Height of the wet concrete pour (mm): Design Guide 6, 4.3 and Design Guide 38, 2.2.1.2 and Chapter 6")

    @model_validator(mode="after")
    def data_of_the_declared_kind(self):
        kind = self.kind
        rules = (
            (
                self.pour_height is not None and kind not in {"filled", "wall"},
                "composite.pour_height corresponde solo a kind = filled o wall.",
            ),
            (self.box is not None and kind != "filled", "composite.box corresponde solo a kind = filled."),
            (
                (kind == "c_wall") != (self.c_wall is not None),
                "composite.c_wall corresponde solo a kind = c_wall, y es obligatorio en ese caso.",
            ),
            (
                (kind == "coupling_beam") != (self.coupling_beam is not None),
                "composite.coupling_beam corresponde solo a kind = coupling_beam, y es obligatorio en ese caso.",
            ),
            (self.fire is not None and kind != "wall", "composite.fire corresponde solo a kind = wall (Guía 38, Capítulo 6)."),
            (
                self.second_order is not None and kind not in {"filled", "encased", "wall"},
                "composite.second_order se aplica a rellenos, embebidos y muros planos.",
            ),
            (
                self.anchor is not None and kind in {"c_wall", "coupling_beam"},
                "composite.anchor (I8.3) no está disponible para muros en C ni vigas de acoplamiento.",
            ),
            (
                self.biaxial_shape_factor and self.interaction != "M2S",
                "composite.biaxial_shape_factor solo se aplica con interaction = M2S.",
            ),
            (
                kind in {"c_wall", "coupling_beam"} and self.interaction is not None,
                "Muros en C y vigas de acoplamiento usan la distribución plástica; no indique composite.interaction.",
            ),
            (
                (kind == "encased") != (self.encased is not None),
                "composite.encased corresponde solo a kind = encased, y es obligatorio en ese caso.",
            ),
            ((kind == "beam") != (self.beam is not None), "composite.beam corresponde solo a kind = beam, y es obligatorio en ese caso."),
            ((kind == "wall") != (self.wall is not None), "composite.wall corresponde solo a kind = wall, y es obligatorio en ese caso."),
            (self.filled is not None and kind != "filled", "composite.filled corresponde solo a kind = filled."),
            (
                kind == "wall" and self.interaction is not None,
                "Los muros usan la distribución plástica de I5(c); no indique composite.interaction.",
            ),
        )
        for failed, message in rules:
            if failed:
                raise ValueError(message)
        return self


class CustomSectionType(str, Enum):
    SOLID_CIRCULAR = "SOLID_CIRCULAR"
    SOLID_RECTANGULAR = "SOLID_RECTANGULAR"
    I_BUILT_UP = "I_BUILT_UP"


class FlangePlate(InputModel):
    b: PositiveNumber = Field(..., description="Flange plate width (mm)")
    t: PositiveNumber = Field(..., description="Flange plate thickness (mm)")


class CustomSection(InputModel):
    type: CustomSectionType
    diameter: PositiveNumber | None = Field(None, description="Diameter of a solid circular section (mm)")
    H: PositiveNumber | None = Field(None, description="Height of a solid rectangular section (mm)")
    B: PositiveNumber | None = Field(None, description="Width of a solid rectangular section (mm)")
    d: PositiveNumber | None = Field(None, description="Welded built-up I: total depth along axis 2 (mm)")
    tw: PositiveNumber | None = Field(None, description="Welded built-up I: web thickness (mm)")
    flange_plus2: FlangePlate | None = Field(None, description="Welded built-up I: flange plate on the +2 face")
    flange_minus2: FlangePlate | None = Field(None, description="Welded built-up I: flange plate on the -2 face")

    @model_validator(mode="after")
    def validate_dimensions(self):
        given = {name for name in ("diameter", "H", "B", "d", "tw", "flange_plus2", "flange_minus2") if getattr(self, name) is not None}
        needed = {CustomSectionType.SOLID_CIRCULAR: {"diameter"}, CustomSectionType.SOLID_RECTANGULAR: {"H", "B"},
                  CustomSectionType.I_BUILT_UP: {"d", "tw", "flange_plus2", "flange_minus2"}}[self.type]
        if given != needed:
            raise ValueError(f"{self.type.value} requires {', '.join(sorted(needed))} only.")
        return self


class Deflections(InputModel):
    """Deflections from the user's analysis (mm); the program does not calculate them."""
    live_short: NonNegativeNumber = Field(..., description="Live load, short term (mm)")
    dead_short: NonNegativeNumber = Field(..., description="Dead load, short term (mm)")
    total_long: NonNegativeNumber = Field(..., description="Live + dead load, long term (mm)")


class DeflectionDivisors(InputModel):
    """n of each limit L/n, with L the effective span for deflections."""
    live_short: PositiveNumber
    dead_short: PositiveNumber
    total_long: PositiveNumber


class Serviceability(InputModel):
    """Deflection review of the member. AISC 360-22 Chapter L gives no numeric limits: they are the user's criteria."""
    actual_span: PositiveNumber = Field(..., description="Actual span (mm); reported only")
    effective_span: PositiveNumber = Field(..., description="Effective span for deflections (mm): the L of the limits L/n")
    deflections: Deflections
    limit_divisors: DeflectionDivisors
    reference_section: NonBlankString | None = Field(
        None, description="Catalog shape the deflections were computed with; each shape scales them by Ix_ref/Ix (required in a design)")


# Seismic force-resisting systems of AISC 341-22 (Chapters E to H) and the design level each one implies. C-PRMF has
# moderately ductile members (G4): intermediate. GRAVITY is a member outside the seismic force-resisting system, level
# "nsrs": nothing of AISC 341-22 applies to it (user's decisions of 2026-12-03).
SYSTEM_LEVEL = {
    "OMF": "ordinary", "IMF": "intermediate", "SMF": "special", "STMF": "special", "OCCS": "ordinary", "SCCS": "special",
    "OCBF": "ordinary", "SCBF": "special", "EBF": "special", "BRBF": "special", "SPSW": "special",
    "C-OMF": "ordinary", "C-IMF": "intermediate", "C-SMF": "special", "C-PRMF": "intermediate",
    "C-OBF": "ordinary", "C-SCBF": "special", "C-EBF": "special", "C-OSW": "ordinary", "C-SSW": "special",
    "C-PSW/CE": "special", "C-PSW/CF": "special", "CC-PSW/CF": "special",
    "NOT_DETAILED": "none", "GRAVITY": "nsrs",
}
BRACED_SYSTEMS = ("OCBF", "SCBF", "EBF", "BRBF", "C-OBF", "C-SCBF", "C-EBF")


class Classification(InputModel):
    """What the member is and the seismic system it belongs to. Required in every JSON input (user's decision of
    2026-12-01); the width-to-thickness limits (D1.1) and the brace slenderness of AISC 341-22 come from it."""
    member_role: Literal["beam", "column", "brace", "link", "collector", "truss_chord", "truss_web", "purlin", "girt", "wall",
                         "coupling_beam"]
    seismic_level: Literal["special", "intermediate", "ordinary", "none", "nsrs"] = Field(
        ..., description="Seismic design level of the system: special (DES), intermediate or moderate (DMO), ordinary (DMI), none "
                         "(system not detailed for seismic resistance, R = 3) or nsrs (member outside the seismic force-resisting "
                         "system: AISC 341-22 does not apply)")
    system: Literal["OMF", "IMF", "SMF", "STMF", "OCCS", "SCCS", "OCBF", "SCBF", "EBF", "BRBF", "SPSW", "C-OMF", "C-IMF",
                    "C-SMF", "C-PRMF", "C-OBF", "C-SCBF", "C-EBF", "C-OSW", "C-SSW", "C-PSW/CE", "C-PSW/CF", "CC-PSW/CF",
                    "NOT_DETAILED", "GRAVITY"]
    brace_configuration: Literal["V", "inverted_V", "X", "single_diagonal", "K"] | None = Field(
        None, description="Braces of a braced system, required: V, inverted V, X, single diagonal or K (F1.4b, F2.4c)")
    special_segment: StrictBool | None = Field(
        None, description="STMF chords and diagonal web members, required: whether the member is in the special segment (E4.5c)")
    link_length: PositiveNumber | None = Field(
        None, description="EBF and C-EBF links, required: link length e (mm), for the exception of F3.5b to D1.1")

    @model_validator(mode="after")
    def level_of_the_system(self):
        level = SYSTEM_LEVEL[self.system]
        if level != self.seismic_level:
            raise ValueError(f"classification: el sistema {self.system} es de nivel {level}, no {self.seismic_level}.")
        brace = self.member_role == "brace" and self.system in BRACED_SYSTEMS
        segment = self.member_role in {"truss_chord", "truss_web"} and self.system == "STMF"
        link = self.member_role == "link" and self.system in {"EBF", "C-EBF"}
        for field, needed, where in (("brace_configuration", brace, "las riostras de un sistema arriostrado"),
                                     ("special_segment", segment, "los cordones y diagonales de STMF"),
                                     ("link_length", link, "los enlaces de EBF y C-EBF")):
            if needed and getattr(self, field) is None:
                raise ValueError(f"classification.{field} es obligatorio en {where}.")
            if not needed and getattr(self, field) is not None:
                raise ValueError(f"classification.{field} solo se declara en {where}.")
        return self


class Quantities(InputModel):
    """Member quantities for weight, paint surface and cost; not AISC 360. W and PB come from the catalog."""
    fabricated_length: PositiveNumber = Field(
        ..., description="Member length as fabricated (mm): weight, surface area and the D1 User Note L/r")
    weight_per_m: PositiveNumber | None = Field(
        None, description="Weight (kg/m): only for sections built from the input (custom_section, walls, boxes), never a catalog one")
    perimeter: PositiveNumber | None = Field(
        None, description="Perimeter to paint (mm): only for sections built from the input; never with a catalog shape")


class Costs(InputModel):
    """Unit costs of the member, in the currency the user names: steel by weight and three surface items by area."""
    currency: NonBlankString = Field(..., description="Currency label, e.g. COP or USD")
    steel_per_kg: NonNegativeNumber = Field(..., description="Steel supplied and fabricated, per kg")
    surface_treatment_per_m2: NonNegativeNumber = Field(..., description="Surface preparation, per m2")
    anticorrosive_per_m2: NonNegativeNumber = Field(..., description="Anticorrosive scheme, per m2")
    finish_per_m2: NonNegativeNumber = Field(..., description="Finish coat, per m2")


class SteelCase(InputModel):
    section_name: NonBlankString
    material: Material
    condition: Literal["ultimate", "construction", "fire"] = Field(
        "ultimate", description="Condition of this load case: ultimate, construction (steel section alone, Mu and Vu) or fire")
    serviceability: Serviceability | None = None
    P: FiniteNumber = Field(0.0, description="Required axial strength (kN), ETABS sign: > 0 tension (Chapter D), < 0 compression "
                                             "(Chapter E); LRFD load combination")
    Mx_3: FiniteNumber = Field(0.0, description="Required flexural strength about x, axis 3 (kN*m); > 0 compresses the +2 face")
    My_2: FiniteNumber = Field(0.0, description="Required flexural strength about y, axis 2 (kN*m); > 0 compresses the +3 face")
    Vy_2: FiniteNumber = Field(0.0, description="Required shear strength along y, axis 2, that accompanies Mx_3 "
                                                "(web of I-shapes, H walls of HSS) (kN), Chapter G")
    Vx_3: FiniteNumber = Field(0.0, description="Required shear strength along x, axis 3, that accompanies My_2 (kN), Chapter G")
    heel: AngleHeel | None = Field(None, description="Angles with flexure: orientation of the heel (single) or back (double)")
    lengths: Lengths | None = Field(
        None,
        description="Unbraced lengths of this case, or {ultimate, construction}: the one of its condition is taken (fire uses ultimate)",
    )
    fire: FireBasis | None = Field(None, description="Temperatures of a case with condition = fire (Appendix 4, 4.2.4d)")
    factors: Factors = Field(default_factory=Factors)
    single_angle_e5: SingleAngleE5Basis | None = None
    double_angle_e6: DoubleAngleE6Basis | None = None
    tension: TensionBasis | None = None
    flexure: FlexureBasis | None = None
    shear: ShearBasis | None = None
    stiffeners: TransverseStiffeners | None = Field(None, description="Transverse stiffeners of the web (Chapter G)")
    tau_b: PositiveNumber | None = Field(
        None,
        le=1,
        description="Stiffness reduction parameter of composite members for the direct analysis method, entered by the user; "
        "required, or the status is INCOMPLETE. Noncomposite members always use 1.0 (C2.3(c)): no other value is accepted",
    )
    custom_section: CustomSection | None = None
    composite: CompositeBasis | None = None
    classification: Classification | None = Field(None, description="Member role, seismic level and system; required in a JSON input")
    quantities: Quantities | None = Field(None, description="Length (and, for sections built from the input, W and perimeter)")
    cost: Costs | None = Field(None, description="Unit costs; they need quantities")

    @model_validator(mode="before")
    @classmethod
    def lengths_of_the_condition(cls, data):
        lengths = data.get("lengths") if isinstance(data, dict) else None
        if not isinstance(lengths, dict) or not {"ultimate", "construction"} & set(lengths):
            return data
        if set(lengths) - {"ultimate", "construction"}:
            raise ValueError("lengths: indique Lx_3, Ly_2, Lz_1 o bien ultimate y construction, no ambos.")
        return {**data, "lengths": lengths.get("construction" if data.get("condition") == "construction" else "ultimate")}

    @model_validator(mode="after")
    def demand(self):
        if self.composite is not None and self.custom_section is not None:
            raise ValueError("Un miembro compuesto usa un perfil del catálogo, no custom_section.")
        if self.cost is not None and self.quantities is None:
            raise ValueError("cost requiere quantities.fabricated_length (longitud del miembro) para el peso y el área superficial.")
        composite = self.composite
        self._data_of_the_condition()
        if composite is not None and composite.second_order is not None:
            if self.P or self.Mx_3 or self.My_2:
                raise ValueError("Con composite.second_order, P, Mx_3 y My_2 salen de A-8-1 y A-8-2; no los indique.")
            if self.lengths is None:
                raise ValueError("composite.second_order requiere lengths.")
        if not any((self.P, self.Mx_3, self.My_2, self.Vy_2, self.Vx_3,
                    composite and (composite.anchor or composite.second_order))):
            raise ValueError("La combinación debe tener al menos una demanda distinta de cero "
                             "(P, Mx_3, My_2, Vy_2, Vx_3).")
        if self.composite is None and self.tau_b not in (None, 1.0):
            raise ValueError("En miembros no compuestos τb es siempre 1.0 (C2.3(c)); no indique otro valor.")
        if self.P < 0 and self.lengths is None:
            raise ValueError("La compresión requiere lengths (Lx_3, Ly_2, Lz_1).")
        return self

    def _data_of_the_condition(self):
        composite = self.composite
        if self.condition == "construction" and (self.P or (composite is not None and composite.second_order)):
            raise ValueError("Un case de construcción revisa solo flexión y cortante con el acero solo: no indique P ni second_order.")
        if (self.condition == "fire") != (self.fire is not None):
            raise ValueError("condition = fire y fire (temperaturas, Apéndice 4, 4.2.4d) van juntos.")
        if composite is not None and composite.fire is not None and self.condition != "fire":
            raise ValueError("composite.fire solo se indica en un case con condition = fire.")
        if self.condition == "fire" and composite is not None and (composite.second_order or composite.anchor):
            raise ValueError("Un case de incendio no admite composite.second_order ni composite.anchor (Apéndice 4, 4.2.4d no los trata).")
        if self.fire is not None:
            self._temperatures_of_each_material(self.fire)

    def _temperatures_of_each_material(self, fire: FireBasis):
        """Each material present has its temperature, always (user's decision DA4-9): the JSON states them, nothing is assumed."""
        composite = self.composite
        concrete_given = {
            "uniform": fire.concrete_temperature is not None,
            "layers": fire.concrete_layers is not None,
            "panels": fire.web_layers is not None,
        }
        if composite is None:
            if any(concrete_given.values()) or fire.bar_temperature is not None:
                raise ValueError("Un miembro de acero solo lleva fire.steel_temperature.")
            return
        allowed = {"filled": {"uniform"}, "encased": {"uniform"}, "beam": {"uniform"}, "wall": {"uniform", "layers"},
                   "coupling_beam": {"uniform", "layers"}, "c_wall": {"uniform", "panels"}}[composite.kind]
        given = {name for name, value in concrete_given.items() if value}
        if not given:
            raise ValueError("Un case de incendio debe indicar la temperatura del concreto (fire.concrete_temperature o su perfil).")
        if given - allowed:
            raise ValueError(f"composite.kind = {composite.kind} no admite ese perfil de temperaturas del concreto.")
        bars = composite.encased or composite.filled
        if bars and fire.bar_temperature is None:
            raise ValueError("Un miembro con barras debe indicar fire.bar_temperature.")
        if not bars and fire.bar_temperature is not None:
            raise ValueError("fire.bar_temperature corresponde a un miembro con barras.")


class Status(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    INCOMPLETE = "INCOMPLETE"


def worst_status(statuses) -> Status:
    """A known failure is never hidden by incompleteness; PASS only when every status is PASS."""
    statuses = set(statuses)
    if Status.FAIL in statuses:
        return Status.FAIL
    return Status.INCOMPLETE if Status.INCOMPLETE in statuses else Status.PASS


class Obligation(BaseModel):
    """A limit state required by the applicable chapter, derived independently of the selection."""
    id: str
    provision: str
    reason: str
    satisfied_by: str | None = None


class Check(BaseModel):
    """One required strength of a load combination (axial, flexure or shear) or their interaction (H)."""
    id: Literal["axial", "flexure_x_3", "flexure_y_2", "flexure_w", "flexure_z", "shear_y_2", "shear_x_3", "interaction", "anchor",
                "fire"]
    chapter: Literal["D", "E", "F", "G", "H", "I"]
    demand: float = Field(..., description="|P| or |V| (kN), |M| (kN*m); interaction value for Chapter H")
    unit: Literal["kN", "kN·m", "–"]
    status: Status
    capacity: float | None = Field(None, description="Design strength phi*Rn (LRFD); 1.0 for Chapter H")
    ratio: float | None = None
    result: dict | None = Field(None, description="Full chapter result (modes, equations, intermediates)")
    obligations: list[Obligation] = Field(default_factory=list)
    errors: list[dict] = Field(default_factory=list)


class DesignResult(BaseModel):
    section: str
    family: str
    status: Status
    condition: str = "ultimate"
    serviceability: list = Field(
        default_factory=list, description="Deflections against their limits; informative, they do not decide the status"
    )
    fire: dict | None = Field(None, description="Temperatures and retention factors of a fire case (Appendix 4)")
    section_data: dict = Field(default_factory=dict, description="Section properties used (mm units) and catalog provenance")
    checks: list[Check] = Field(default_factory=list)
    stiffness: dict = Field(
        default_factory=dict, description="Elastic, effective and direct-analysis stiffnesses (N, mm), whatever the demands"
    )
    requirements: dict = Field(default_factory=dict, description="Technical requirements by mechanical and geometric properties")
    interaction_diagrams: list = Field(default_factory=list, description="Interaction diagrams of Manual Tables 6-2a to 6-4; informative")
    quantities: dict | None = Field(None, description="Weight, surface area and cost of the member; not AISC 360, no effect on the status")
    scope: str = (
        "Resistencia del miembro según ANSI/AISC 360-22 (LRFD): Capítulos D (tracción), E (compresión), "
        "F (flexión), G (cortante), H (interacción H1, H2 en ángulos simples y H4) e I (miembros compuestos: I2, I3, I4, "
        "I5, I8.2 e I8.3; Apéndices 2, 4 (incendio, método simple) y 8.1). Lo calculado con AISC Design Guide 6 y 38 lo indica "
        "cada chequeo: no "
        "es norma. Longitudes efectivas, análisis estructural, combinaciones de carga, conexiones, torsión y demás "
        "capítulos quedan fuera de este resultado."
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def ratio(self) -> float | None:
        """Largest demand/capacity ratio among the evaluated checks."""
        ratios = [c.ratio for c in self.checks if c.ratio is not None]
        return max(ratios) if ratios else None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def errors(self) -> list[dict]:
        out = [{**e, "check": c.id} for c in self.checks for e in c.errors]
        return out + [{"code": "TECHNICAL_REQUIREMENT_NOT_MET", "message": r["description"], "provision": r["provision"]}
                      for group in self.requirements.values() for r in group if r["status"] == "no_cumple" and r["binding"]] + [
            {"code": "TECHNICAL_REQUIREMENT_MISSING", "message": r["reason"], "provision": r["provision"]}
            for group in self.requirements.values() for r in group if r["status"] == "sin_dato"]

    # Convenience accessors for the axial check (Python API; not serialized).
    def check(self, check_id: str) -> Check | None:
        return next((c for c in self.checks if c.id == check_id), None)

    @property
    def chapter(self) -> str | None:
        axial = self.check("axial")
        return axial.chapter if axial else None

    @property
    def compression(self) -> dict | None:
        axial = self.check("axial")
        return axial.result if axial and axial.chapter == "E" else None

    @property
    def tension(self) -> dict | None:
        axial = self.check("axial")
        return axial.result if axial and axial.chapter == "D" else None

    @property
    def capacity_kN(self) -> float | None:
        axial = self.check("axial")
        return axial.capacity if axial else None

    @property
    def demand_kN(self) -> float | None:
        axial = self.check("axial")
        return axial.demand if axial else None

    @property
    def obligations(self) -> list[Obligation]:
        return [o for c in self.checks for o in c.obligations]

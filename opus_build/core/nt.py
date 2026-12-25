"""Terse node-tree builder used by every shader and geometry-node tree."""
import bpy

_SOCK = bpy.types.NodeSocket


class NT:
    def __init__(self, tree):
        self.t = tree
        self.x = 0

    def set(self, sock, v):
        if isinstance(v, _SOCK):
            self.t.links.new(v, sock)
        elif isinstance(v, bpy.types.Node):
            self.t.links.new(next(o for o in v.outputs if o.enabled), sock)
        elif v is not None:
            if hasattr(sock.default_value, "__len__") and not isinstance(v, str):
                v = tuple(v) if hasattr(v, "__len__") else (v,) * len(sock.default_value)
                if len(sock.default_value) == 4 and len(v) == 3:
                    v = (*v, 1.0)
            sock.default_value = v

    def n(self, kind, inp=None, **props):
        nd = self.t.nodes.new(kind)
        self.x += 40
        nd.location = (self.x, -(self.x % 600))
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inp or {}).items():
            self.set(nd.inputs[k], v)
        return nd

    # scalar maths ------------------------------------------------------------
    def m(self, op, a, b=None, c=None, clamp=False):
        nd = self.n("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.set(nd.inputs[i], v)
        return nd.outputs[0]

    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def pow(self, a, b): return self.m("POWER", a, b)

    def step(self, v, a, b, lo=0.0, hi=1.0):
        """Smoothstep remap."""
        nd = self.n("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP")
        for k, q in (("Value", v), ("From Min", a), ("From Max", b), ("To Min", lo), ("To Max", hi)):
            self.set(nd.inputs[k], q)
        return nd.outputs["Result"]

    def mix(self, f, a, b, mode="MIX"):
        nd = self.n("ShaderNodeMix", data_type="RGBA", blend_type=mode)
        self.set(nd.inputs[0], f); self.set(nd.inputs[6], a); self.set(nd.inputs[7], b)
        return nd.outputs[2]

    def lerp(self, f, a, b):
        nd = self.n("ShaderNodeMix", data_type="FLOAT")
        self.set(nd.inputs[0], f); self.set(nd.inputs[2], a); self.set(nd.inputs[3], b)
        return nd.outputs[0]

    def tint(self, col, k):
        return self.mix(1.0, col, k, "MULTIPLY")

    # vectors / textures --------------------------------------------------------
    def pos(self): return self.n("ShaderNodeNewGeometry").outputs["Position"]
    def obj(self): return self.n("ShaderNodeTexCoord").outputs["Object"]
    def uv(self): return self.n("ShaderNodeTexCoord").outputs["UV"]
    def rnd(self): return self.n("ShaderNodeObjectInfo").outputs["Random"]

    def map(self, v, scale=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0)):
        s = scale if hasattr(scale, "__len__") else (scale,) * 3
        return self.n("ShaderNodeMapping", {"Vector": v, "Scale": s, "Location": loc, "Rotation": rot}).outputs[0]

    def xyz(self, v):
        o = self.n("ShaderNodeSeparateXYZ", {0: v}).outputs
        return o[0], o[1], o[2]

    def comb(self, x, y, z):
        return self.n("ShaderNodeCombineXYZ", {0: x, 1: y, 2: z}).outputs[0]

    def noise(self, v, scale=5.0, detail=3.0, rough=0.5, dist=0.0, color=False):
        nd = self.n("ShaderNodeTexNoise", {"Vector": v, "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": dist})
        return nd.outputs[1 if color else 0]

    def voro(self, v, scale=5.0, out="Distance", feature="F1", rand=1.0):
        nd = self.n("ShaderNodeTexVoronoi", {"Vector": v, "Scale": scale, "Randomness": rand}, feature=feature)
        return nd.outputs[out]

    def img(self, image, v=None, box=False, alpha=False, ext="REPEAT"):
        nd = self.n("ShaderNodeTexImage", image=image, extension=ext)
        if box:
            nd.projection, nd.projection_blend = "BOX", 0.25
        if v is not None:
            self.set(nd.inputs[0], v)
        return (nd.outputs[0], nd.outputs[1]) if alpha else nd.outputs[0]

    def bump(self, h, strength=1.0, dist=0.01, normal=None):
        inp = {"Height": h, "Strength": strength, "Distance": dist}
        if normal is not None:
            inp["Normal"] = normal
        return self.n("ShaderNodeBump", inp).outputs[0]

    def nmap(self, col, strength=1.0):
        return self.n("ShaderNodeNormalMap", {"Color": col, "Strength": strength}).outputs[0]

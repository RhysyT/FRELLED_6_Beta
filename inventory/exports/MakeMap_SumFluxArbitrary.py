# ChatGPT code for generating an integer point cloud within a mesh of arbitrary complexity. Unlike other methods considered
# here, this one actually works !
# Core of the method is to do raytracting for each point along all three axes. If a ray hits the mesh once (odd number of
# times) it's likely inside the mesh. If it hits it twice (even number), it's outside. This code assumes that if two or three
# rays have an even hit count, then it's inside the mesh, otherwise it's considered to be outside. Hence large holes in the
# surface don't prevent the mesh being filled up to that point.

import bpy
import bmesh
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import imp

# Internal script imported as a function
import GetRegList
imp.reload(GetRegList) 
from GetRegList import getselectedobjects

scene = bpy.context.scene

# Simplify syntax
AP = bpy.data.scenes['Blender Data'].analysis_props

# Get a list of all selected objects. We'll use this to restore the selection state when all is said and done
allselectedobs = getselectedobjects()
# Also get the active object
activeob = bpy.context.scene.objects.active

# For raytracing to determine if a point is inside a mesh (see ray_hit_count)
rayshift = 1.0e-5


# SUBROUTINES
# Build a Bounding Volume Hierarchy tree from the object's mesh in world coordinates. This is a clever Blender-internal
# thing which makes evaluating the raytracing results much faster by allowing most mesh points to be skipped.
# Returns: bvh, bbox_min, bbox_max
def build_world_bvh(obj, scene, use_modifiers=True):
    temp_mesh = obj.to_mesh(scene, use_modifiers, 'PREVIEW')

    bm = bmesh.new()
    bm.from_mesh(temp_mesh)

    # Triangulate for reliable ray casting
    bmesh.ops.triangulate(bm, faces=bm.faces)

    # Move mesh into world coordinates
    bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts)

    # World-space bounding box from actual vertices
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]

    bbox_min = Vector((min(xs), min(ys), min(zs)))
    bbox_max = Vector((max(xs), max(ys), max(zs)))

    bvh = BVHTree.FromBMesh(bm)

    bm.free()
    bpy.data.meshes.remove(temp_mesh)

    return bvh, bbox_min, bbox_max


# Count how many times a ray intersects the mesh
# Odd count  -> point is inside
# Even count -> point is outside
def ray_hit_count(bvh, origin, direction, max_distance):
    global rayshift
    count = 0
    start = origin.copy()

    # Continuously find the ray hits until there's nothing left, at which point use "break" to halt the loop
    # Raycasting only finds the first hit, it does NOT counts all hits along the ray. To do this, we continuously shift the
    # starting position of the ray based on the hit, shifting slightly further along (by the small number ray_epsilion) to
    # ensure we don't hit the same point twice. This keeps going until we hit nothing at all
    while True:
        location, normal, index, distance = bvh.ray_cast(start, direction, max_distance)

        if location is None:
            break

        count += 1

        # Step a tiny amount past the hit so we do not hit the same face again
        start = location + direction * rayshift

    return count


# Consider all three directions when doing the raycasting. If a point is enclosed on at least two sides, then it's considered
# to be inside the mesh. This means we don't need to have perfectly closed meshes : a hole one one side doesn't cause problems
# "point" is an individual input x, y, z location
def point_is_inside(bvh, point, ray_length):
    global ray_hit_count
    directions = (
        Vector((1.0, 0.0, 0.0)),
        Vector((0.0, 1.0, 0.0)),
        Vector((0.0, 0.0, 1.0)),
    )

    # Tiny offsets so rays do not start in exactly awkward positions
    offsets = (
        Vector((1.3e-5, 2.1e-5, 3.7e-5)),
        Vector((2.9e-5, 3.1e-5, 1.7e-5)),
        Vector((3.3e-5, 1.9e-5, 2.3e-5)),
    )

    inside_votes = 0

    for direction, offset in zip(directions, offsets):
        hits = ray_hit_count(bvh, point + offset, direction, ray_length)
        if hits % 2 == 1:
            inside_votes += 1

    return (inside_votes >= 2)


# Create a new mesh object for the point cloud
def create_point_cloud_object(name, points, scene):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], [])
    mesh.update()
    
    # Enable point cloud display
    AP.show_points = True
    
    obj = bpy.data.objects.new(name, mesh)
    scene.objects.link(obj)
    
    # Put it on layer 17
    pointlayers = [False]*20
    pointlayers[17] = True
    obj.layers = pointlayers

    # Identity transform because the vertices are already in world coordinates
    obj.location = (0.0, 0.0, 0.0)
    obj.rotation_euler = (0.0, 0.0, 0.0)
    obj.scale = (1.0, 1.0, 1.0)

    return obj


# MAIN CODE
# Check we have a single valid object selected
okayletsdomaths = False
selectedobs = getselectedobjects()

if len(selectedobs) == 1:
    obname = selectedobs[0].name
    if '_RegionWire' in obname or '_isosurf' in obname:
        okayletsdomaths = True
        
if okayletsdomaths == False:
    print('ERROR ! Please ensure that only a single region OR an isosurface/segementation map is selected.')
    raise TypeError('Wrong object type or number of objects selected')


# Because we raised an exception if the check failed, the rest of the code will ONLY excecute if the check passed !
# Set the name of the point cloud object we'll create
if '_Region' in obname:
    obprefix = obname.split('_Region')[0]
    
if '_isosurf' in obname:
    obprefix = obname.split('_isosurf')[0]
    
# Set name for the point cloud object
pointname = obprefix+'_PointCloud'

# Get the Bounding Volume Hierarchy on which we do the raytracing to ensure points are within the volume, and also retrieve
# its dimensions to set the voxels we iterate over
bvh, bbox_min, bbox_max = build_world_bvh(selectedobs[0], scene, use_modifiers=True)

x_min = int(math.ceil(bbox_min.x))
x_max = int(math.floor(bbox_max.x))
y_min = int(math.ceil(bbox_min.y))
y_max = int(math.floor(bbox_max.y))
z_min = int(math.ceil(bbox_min.z))
z_max = int(math.floor(bbox_max.z))

# Set the maximum size for the ray, based on the size of the bounding box plus a bit more for safety
diag = (bbox_max - bbox_min).length
ray_length = diag + 10.0

# Array to hold the points which are inside the mesh, used for creating the vertices
points = []

# Do the actual evaluation for each integer point within the bounding box
for x in range(x_min, x_max + 1):
    sys.stdout.write('\r')
    sys.stdout.write('Operating on slice '+str(x)+' of '+str(x_max))
    sys.stdout.flush()
    
    for y in range(y_min, y_max + 1):
        for z in range(z_min, z_max + 1):
            p = Vector((float(x), float(y), float(z)))

            if point_is_inside(bvh, p, ray_length):
                points.append((p.x, p.y, p.z))

print('')
print("Creating point cloud object with", len(points), "points...")
scene = bpy.context.scene
new_obj = create_point_cloud_object(pointname, points, scene)

# Deselect all objects
bpy.ops.object.select_all(action='DESELECT')

# Select the new object so that _SumFlux5 will operate on it
new_obj.select = True
scene.objects.active = new_obj
scene.update()

# Now we just call SumFlux5 to write the point cloud to a text file and do the summation
exec(bpy.data.texts['MakeMap_SumFlux5.py'].as_string())

# Deselect everything so we can restore the original selection, also need to remove the active object (which will be the point
# cloud mesh just created) otherwise this isn't properly deselected
bpy.context.scene.objects.active = None
bpy.ops.object.select_all(action='DESELECT')
scene.update()

# Restore object selection status
for obj in scene.objects:
    if obj in allselectedobs:
        obj.select = True
        
# Restore the active object
bpy.context.scene.objects.active = activeob 

print("Done !")
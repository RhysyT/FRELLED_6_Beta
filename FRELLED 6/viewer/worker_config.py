"""Shared worker policy for Blender and the standalone exporter."""
import os


def default_workers():
    # Logical CPUs available to this process, leaving two for other work.
    available = os.process_cpu_count() or os.cpu_count() or 1
    return max(1, available - 2)


def worker_count(request):
    count = request.get('workers')
    if count is None:
        count = default_workers()
    if type(count) is not int or count < 1:
        raise ValueError('Image worker count must be a positive integer')
    return count


def process_limit(request):
    workers = worker_count(request)
    # Serial conversion runs in the coordinator without starting a pool.
    parallel = request['operation'] == 'export' and workers > 1
    # POSIX spawn also owns a multiprocessing resource-tracker process.
    return 1 + (workers + (os.name != 'nt') if parallel else 0)

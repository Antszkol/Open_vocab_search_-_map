import os
from glob import glob

from setuptools import find_packages, setup

package_name = 'obj_bringup'


def tree(src_dir):
    """data_files entries for every file under src_dir, keeping the subfolder layout."""
    entries = []
    for root, _, files in os.walk(src_dir):
        if files:
            entries.append((os.path.join('share', package_name, root),
                            [os.path.join(root, f) for f in files]))
    return entries

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'worlds'), glob('worlds/*.sdf')),
    ] + tree('config/rosbot'),
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='antszkol',
    maintainer_email='biskupskiantoni@gmail.com',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
        ],
    },
)

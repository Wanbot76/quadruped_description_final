from setuptools import setup
import os
from glob import glob

package_name = 'quadruped_description_final'

setup(
    name=package_name,
    version='0.0.1',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        (os.path.join('share', package_name, 'urdf'), glob('urdf/*')),
        (os.path.join('share', package_name, 'meshes'), glob('meshes/*')),
        (os.path.join('share', package_name, 'config'), glob('config/*'))
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='author',
    maintainer_email='todo@todo.com',
    description='Quadruped robot description and control package',
    license='MIT',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'effort_walk = quadruped_description_final.effort_walk:main',
            'effort_gait = quadruped_description_final.effort_gait_controller:main',
            'pd_stand = quadruped_description_final.pd_stand:main',
        ],
    },
)
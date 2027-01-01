import torch
import numpy as np

# Create a tensor from a list of lists
# Create a tensor directly from data
data = [[1, 2], [3, 4]]
tensor_data = torch.tensor(data)
print(f"Tensor from list of lists: \n {tensor_data} \n")

# Create a tensor from a Numpy array
np_array = np.array(data)
x_np = torch.from_numpy(np_array)
print(f"Tensor from Numpy array: \n {x_np} \n")

# Create a tensor from another tensor
x_ones = torch.ones_like(
    tensor_data
)  # Create a tensor of ones with the same shape as tensor_data
print(f"Ones Tensor: \n {x_ones} \n")

x_rand = torch.rand_like(
    tensor_data, dtype=torch.float
)  # Create a tensor of random numbers with the same shape as tensor_data
print(f"Random Tensor: \n {x_rand} \n")

propellant_flow = [2.4, 8.7, 4.2, 5.1, 9.8]
propellant_results = torch.tensor(propellant_flow)
print(f"Tensor from propellant flow list: \n {propellant_results} \n")
size = torch.Size(propellant_results.shape)
print(f"Size of propellant results tensor: \n {size} \n")
